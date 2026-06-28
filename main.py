"""
Main simulation runner for the LLM-Powered Autonomous Trading Agents project.

This script orchestrates the complete trading agent ecosystem in action:
- Initializes market simulator with synthetic assets
- Creates multiple specialized trading agents
- Runs coordinated trading simulation
- Displays results and performance metrics
"""

import asyncio
import logging
from datetime import datetime
from pathlib import Path
import sys
import json
import time
import argparse
from typing import Any, Dict

# Custom JSON encoder for datetime
class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj: Any) -> Any:
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

# Add src to Python path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    from agent_manager import AgentManager
    from market_simulator import MarketSimulator
    from data_services import DataServices
    from portfolio_manager import PortfolioManager
    from communication_hub import CommunicationHub, MessageHandler, MessageType, MessagePriority
    from config import AppConfig, get_config
    from llm_client import create_llm_client
    from terminal_display import TerminalDisplay
except ImportError as e:
    # Fallback for development environment
    from src.agent_manager import AgentManager
    from src.market_simulator import MarketSimulator
    from src.data_services import DataServices
    from src.portfolio_manager import PortfolioManager
    from src.communication_hub import CommunicationHub, MessageHandler, MessageType, MessagePriority
    from src.config import AppConfig, get_config
    from src.llm_client import create_llm_client
    from src.terminal_display import TerminalDisplay


# Configure logging to use standard library instead of loguru for compatibility
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('trading_simulation.log')
    ]
)
logger = logging.getLogger(__name__)


class SimpleMessageHandler(MessageHandler):
    """Simple message handler for demonstration."""
    
    async def handle_message(self, message):
        """Handle incoming messages."""
        logger.info(f"Agent {self.agent_id} received message: {message.subject}")
        
        # Simple auto-response for coordination requests
        if message.message_type == MessageType.COORDINATION_REQUEST:
            return {
                "status": "acknowledged",
                "agent_id": self.agent_id,
                "timestamp": datetime.now(),
                "response": "Coordination request acknowledged"
            }
        
        return None


class TradingSimulation:
    """Main trading simulation orchestrator."""
    
    def __init__(self):
        """Initialize the trading simulation."""
        # Load configuration (env + TOML)
        self.config = get_config()
        
        # Initialize terminal display
        self.display = TerminalDisplay()
        
        # Initialize LLM client for agents (use AppConfig to supply non-secret + .env secret)
        provider = self.config.llm.provider
        api_key = None
        if provider == "openrouter":
            api_key = getattr(self.config, "LLM__OPENROUTER_API_KEY", None)
        elif provider == "openai":
            api_key = getattr(self.config, "LLM__OPENAI_API_KEY", None)
        elif provider == "anthropic":
            api_key = getattr(self.config, "LLM__ANTHROPIC_API_KEY", None)
        try:
            self.llm_client = create_llm_client(self.config, api_key=api_key)
            logger.info(f"Initialized LLM client: {self.config.llm.provider}")
        except Exception as e:
            logger.warning(f"Failed to initialize LLM client ({e}); falling back to mock.")
            self.llm_client = create_llm_client("mock")
        
        # Initialize core components
        self.agent_manager = AgentManager()
        self.market_simulator = MarketSimulator()
        self.data_services = DataServices()
        self.portfolio_manager = PortfolioManager()
        self.communication_hub = CommunicationHub()

        # Simulation parameters
        self.simulation_duration = self.config.simulation.simulation_duration
        self.trading_symbols = self.config.simulation.trading_symbols

        logger.info("Trading Simulation initialized")
    
    async def setup_environment(self):
        """Set up the complete trading environment."""
        logger.info("Setting up trading environment...")
        
        # 1. Setup market simulator with default assets
        self.market_simulator.setup_default_market()
        await self.market_simulator.start_simulation()
        
        # 2. Setup data services
        self.data_services.setup_default_feeds(self.trading_symbols)
        await self.data_services.start()
        
        # 3. Setup portfolio manager
        await self.portfolio_manager.start()
        
        # 4. Create ONE shared portfolio for collaborative trading
        # All agents work together on this single portfolio
        # Only TraderAgent executes trades; others provide analysis/recommendations
        self.portfolio_manager.create_portfolio(
            portfolio_id="main_trading_portfolio",
            initial_cash=1000000,  # $1M starting capital
            name="Collaborative Multi-Agent Trading Portfolio"
        )
        logger.info("Created shared trading portfolio with $1,000,000 initial capital")
        
        # 5. Setup communication hub
        await self.communication_hub.start()
        
        # 6. Setup agent manager
        await self.agent_manager.start()
        
        logger.info("Trading environment setup completed")
    
    async def create_agents(self):
        """Create and configure trading agents."""
        logger.info("Creating trading agents...")
        
        # Agent configurations - all work on ONE shared portfolio
        # Roles:
        #   - MarketMonitor: Observes market conditions, provides intelligence
        #   - ResearchAnalyst: Analyzes stocks, provides recommendations
        #   - RiskManager: Evaluates risk, validates proposed trades
        #   - TraderAgent: ONLY agent that executes actual trades
        agent_configs = [
            {
                "type": "market_monitor",
                "name": "MarketMonitor_Alpha",
                "portfolio_id": "main_trading_portfolio",
                "config": {"monitored_symbols": self.trading_symbols}
            },
            {
                "type": "research_analyst", 
                "name": "ResearchAnalyst_Beta",
                "portfolio_id": "main_trading_portfolio",
                "config": {"watchlist": self.trading_symbols}
            },
            {
                "type": "risk_manager",
                "name": "RiskManager_Gamma",
                "portfolio_id": "main_trading_portfolio",
                "config": {"max_portfolio_risk": 0.15}
            },
            {
                "type": "coordinator",
                "name": "Coordinator_Omega",
                "portfolio_id": "main_trading_portfolio",
                "config": {"require_risk_approval": True, "max_proposals": 3}
            },
            {
                "type": "trader",
                "name": "TraderAgent_Delta",
                "portfolio_id": "main_trading_portfolio",
                "config": {"max_position_size": 100000}
            },
        ]
        
        agent_ids = []
        
        # Create agents with LLM client
        for config in agent_configs:
            agent_id = await self.agent_manager.create_agent(
                agent_type=config["type"],
                name=config["name"],
                config=config.get("config", {}),
                portfolio_id=config.get("portfolio_id"),  # Pass portfolio_id to agents
                llm_client=self.llm_client  # Pass LLM client for real reasoning
            )
            agent_ids.append(agent_id)
            logger.info(f"Created {config['name']} with portfolio {config.get('portfolio_id')}")
            
            # Register with communication hub
            handler = SimpleMessageHandler(agent_id)
            self.communication_hub.register_agent(agent_id, handler)
            
            # Subscribe to relevant channels
            if "monitor" in config["type"]:
                self.communication_hub.subscribe_to_channel(agent_id, "market_data")
            elif "research" in config["type"]:
                self.communication_hub.subscribe_to_channel(agent_id, "research")
            elif "risk" in config["type"]:
                self.communication_hub.subscribe_to_channel(agent_id, "risk_alerts")
            elif "trader" in config["type"]:
                self.communication_hub.subscribe_to_channel(agent_id, "trade_signals")
        
        logger.info(f"Created {len(agent_ids)} trading agents")
        return agent_ids
    
    async def run_trading_rounds(self, rounds: int = 3):
        """Run multiple trading rounds with agent coordination."""
        logger.info(f"Starting {rounds} trading rounds...")
        
        for round_num in range(1, rounds + 1):
            logger.info(f"\n=== TRADING ROUND {round_num} ===")

            round_start = time.perf_counter()
            metrics: Dict[str, float] = {}
            
            with self.display.status_spinner(
                f"Round {round_num}/{rounds}: preparing market data...",
                spinner="line"
            ):
                # Advance market simulation time between rounds to create price movements
                prep_start = time.perf_counter()
                if round_num > 1:
                    self.display.update_status("Advancing simulated clock for new volatility...")
                    await self.market_simulator.advance_time(minutes=120)  # Advance 2 hours between rounds for more volatility

                self.display.update_status("Collecting latest market data...")
                market_data = self.market_simulator.get_market_data()

                self.display.update_status("Gathering research feeds...")
                comprehensive_data = await self.data_services.get_comprehensive_data(self.trading_symbols)

                self.display.update_status("Refreshing portfolio valuations...")
                await self.portfolio_manager.update_all_portfolios(market_data["prices"])
                metrics["data_prep_s"] = time.perf_counter() - prep_start

                portfolio_summary = self.portfolio_manager.get_all_portfolios_summary(market_data["prices"])

                # Prepare context for agents
                context = {
                    "round": round_num,
                    "market_data": market_data,
                    "comprehensive_data": comprehensive_data,
                    "portfolio_data": portfolio_summary,
                    "timestamp": datetime.now(),
                }

                # Run coordinated agent decision cycle
                self.display.update_status("Coordinating agents and waiting for LLM responses...")
                coordination_start = time.perf_counter()
                results = await self.agent_manager.coordinate_agents(context)
                metrics["agent_coordination_s"] = time.perf_counter() - coordination_start

            # Process trading decisions outside of the spinner to avoid conflicting output
            trade_start = time.perf_counter()
            await self._process_trading_decisions(results, market_data["prices"])
            metrics["trade_processing_s"] = time.perf_counter() - trade_start

            # Send market updates via communication hub
            broadcast_start = time.perf_counter()
            await self._broadcast_market_updates(market_data)
            metrics["broadcast_s"] = time.perf_counter() - broadcast_start

            # Display round results
            self._display_round_results(round_num, results, market_data)
            metrics["round_total_s"] = time.perf_counter() - round_start

            # Wait before next round with a visual indicator
            if round_num < rounds:
                cooldown = getattr(self.config.simulation, "cooldown_seconds", 10)
                cooldown_start = time.perf_counter()
                with self.display.status_spinner("Waiting for market to settle before next round...", spinner="dots"):
                    await asyncio.sleep(cooldown)
                metrics["cooldown_s"] = time.perf_counter() - cooldown_start

            self.display.show_round_timings(round_num, metrics)
        
        logger.info("Trading rounds completed")
    
    async def _process_trading_decisions(self, agent_results: dict, current_prices: dict):
        """Process trading decisions from agents."""
        for agent_id, result in agent_results.get("agent_results", {}).items():
            if not result.get("success"):
                continue
            
            decision_data = result.get("decision", {}).get("decision_data", {})
            
            # Check if this is a trading decision
            if decision_data.get("action") in ["buy", "sell"]:
                symbol = decision_data.get("asset")
                quantity = decision_data.get("quantity", 0)
                action = decision_data.get("action")
                
                if symbol and quantity > 0 and symbol in current_prices:
                    price = current_prices[symbol]
                    
                    # Execute trade in the shared portfolio
                    portfolio_id = "main_trading_portfolio"  # Shared portfolio for all agents
                    
                    try:
                        trade_result = await self.portfolio_manager.execute_trade(
                            portfolio_id=portfolio_id,
                            symbol=symbol,
                            quantity=quantity,
                            price=price,
                            trade_type=action,
                            fees=5.0
                        )
                        
                        if trade_result["success"]:
                            # Use Rich display for trade execution
                            self.display.show_trade_execution(action, quantity, symbol, price)
                            print(f"  💰 Trade: {action.upper()} {quantity} {symbol} @ ${price:.2f}")
                        else:
                            logger.warning(f"❌ TRADE REJECTED: {trade_result['error']}")
                            print(f"  ⚠️  Trade rejected: {trade_result['error']}")
                            
                    except Exception as e:
                        logger.error(f"Error executing trade: {e}")
    
    async def _broadcast_market_updates(self, market_data: dict):
        """Broadcast market updates to all agents."""
        await self.communication_hub.broadcast_to_channel(
            sender_id="system",
            channel_name="market_data",
            message_type=MessageType.MARKET_ALERT,
            subject="Market Data Update",
            content={
                "prices": market_data["prices"],
                "changes": market_data["price_changes"],
                "timestamp": market_data["timestamp"],
                "market_sentiment": market_data["market_sentiment"],
            },
            priority=MessagePriority.NORMAL
        )
    
    def _display_round_results(self, round_num: int, results: dict, market_data: dict):
        """Display results from a trading round using Rich formatting."""
        # Show round header
        self.display.show_round_header(round_num, self.config.simulation.rounds)
        
        # Show current market prices
        self.display.show_market_prices(market_data["prices"], market_data["price_changes"])
        
        # Show agent decisions with proper names
        agent_results = results.get("agent_results", {})
        if agent_results:
            # Create mapping of agent_id to agent_name
            agent_names = {agent_id: self.agent_manager.agents[agent_id].name 
                          for agent_id in agent_results.keys() 
                          if agent_id in self.agent_manager.agents}
            self.display.show_agent_decisions(agent_results, agent_names)
        
        # Show portfolio summary
        portfolio_summary = self.portfolio_manager.get_all_portfolios_summary(market_data["prices"])
        for portfolio_id, portfolio_data in portfolio_summary["portfolios"].items():
            self.display.show_portfolio_summary(portfolio_data, market_data["prices"])
    
    async def display_final_results(self):
        """Display final simulation results using Rich formatting."""
        # Get final market state
        market_data = self.market_simulator.get_market_data()
        
        # Portfolio performance
        portfolio_summary = self.portfolio_manager.get_all_portfolios_summary(market_data["prices"])
        
        # Agent statistics
        agent_list = await self.agent_manager.list_agents()
        
        # Communication statistics
        hub_status = self.communication_hub.get_hub_status()
        
        # Market statistics
        market_stats = {
            "prices": market_data["prices"],
            "total_assets": len(market_data["prices"]),
            "market_events": market_data.get("active_events", 0),
            "final_sentiment": market_data.get("market_sentiment", 0)
        }
        
        # Display everything with Rich
        self.display.show_final_results(portfolio_summary, agent_list, hub_status, market_stats)
        print(f"  Messages Exchanged: {hub_status['total_messages']}")
        print(f"  Active Channels: {hub_status['active_channels']}")
        print(f"  Registered Agents: {hub_status['registered_agents']}")
        
        # Market statistics
        sim_status = self.market_simulator.get_simulation_status()
        print(f"\nMarket Statistics:")
        print(f"  Total Assets: {sim_status['total_assets']}")
        print(f"  Market Events: {sim_status['active_events']}")
        print(f"  Final Sentiment: {sim_status['market_sentiment']:.2f}")
    
    async def save_results_to_file(self, filename: str = "simulation_results.json"):
        """Save detailed simulation results to a JSON file."""
        try:
            # Get final market state
            market_data = self.market_simulator.get_market_data()
            
            # Portfolio performance
            portfolio_summary = self.portfolio_manager.get_all_portfolios_summary(market_data["prices"])
            
            # Agent statistics
            agent_list = await self.agent_manager.list_agents()
            
            # Communication statistics
            hub_status = self.communication_hub.get_hub_status()
            
            # Market statistics
            sim_status = self.market_simulator.get_simulation_status()
            
            # Compile comprehensive results
            results = {
                "simulation_metadata": {
                    "timestamp": datetime.now().isoformat(),
                    "duration_seconds": self.simulation_duration,
                    "trading_symbols": self.trading_symbols,
                    "rounds_completed": 3
                },
                "market_data": {
                    "final_prices": market_data["prices"],
                    "price_changes": market_data["price_changes"],
                    "market_sentiment": market_data["market_sentiment"],
                    "volatility_regime": market_data["volatility_regime"],
                    "total_assets": sim_status["total_assets"],
                    "active_events": sim_status["active_events"]
                },
                "portfolio_performance": portfolio_summary,
                "agent_statistics": {
                    (agent.get("agent_id") or agent.get("id") or agent["name"]): {
                        "name": agent["name"],
                        "type": agent["type"],
                        "decisions_made": agent["decisions_made"],
                        "state": agent["state"]
                    }
                    for agent in agent_list
                },
                "communication_statistics": hub_status,
                "summary": {
                    "total_portfolio_value": sum(p["performance"]["current_value"] 
                                                for p in portfolio_summary["portfolios"].values()),
                    "total_pnl": sum(p["performance"]["total_pnl"] 
                                   for p in portfolio_summary["portfolios"].values()),
                    "total_trades": sum(p["performance"]["total_trades"] 
                                      for p in portfolio_summary["portfolios"].values()),
                    "simulation_success": True
                }
            }
            
            # Save to file
            output_path = Path(filename)
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, default=str)
            
            logger.info(f"Results saved to {output_path.absolute()}")
            print(f"📊 Detailed results saved to: {output_path.absolute()}")
            
            return results
            
        except Exception as e:
            logger.error(f"Error saving results: {e}")
            print(f"❌ Error saving results: {e}")
            return None

    async def cleanup(self):
        """Clean up simulation resources."""
        logger.info("Cleaning up simulation resources...")
        
        await self.agent_manager.stop()
        await self.market_simulator.stop_simulation()
        await self.data_services.stop()
        await self.portfolio_manager.stop()
        await self.communication_hub.stop()
        
        logger.info("Cleanup completed")


async def main():
    """Main simulation entry point."""
    simulation = TradingSimulation()
    
    # Show welcome banner
    simulation.display.show_banner()
    simulation.display.show_info("Initializing synthetic market environment...")
    
    try:
        # Setup environment
        with simulation.display.status_spinner("Setting up trading environment...", spinner="dots"):
            await simulation.setup_environment()
        
        # Create agents
        with simulation.display.status_spinner("Creating LLM-powered agents...", spinner="dots"):
            agent_ids = await simulation.create_agents()
        
        simulation.display.show_success(f"Environment ready with {len(agent_ids)} agents")
        simulation.display.show_info("Starting trading simulation...")
        
        # Run trading simulation (configurable rounds)
        await simulation.run_trading_rounds(rounds=simulation.config.simulation.rounds)
        
        # Display final results
        await simulation.display_final_results()
        
        # Save detailed results to file
        with simulation.display.status_spinner("Persisting simulation results to disk...", spinner="dots"):
            await simulation.save_results_to_file()
        
    except KeyboardInterrupt:
        simulation.display.show_error("Simulation interrupted by user")
    except Exception as e:
        simulation.display.show_error(f"Simulation failed: {e}")
        logger.error(f"Simulation error: {e}")
    finally:
        # Cleanup
        await simulation.cleanup()


if __name__ == "__main__":
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='LLM Trading Agents Simulation')
    parser.add_argument('--quiet', '-q', action='store_true',
                       help='Quiet mode - only show tables and results, hide logs')
    args = parser.parse_args()
    
    # Configure logging based on quiet mode
    if args.quiet:
        # In quiet mode, suppress all loguru and logging output except CRITICAL
        import logging
        logging.getLogger().setLevel(logging.CRITICAL)
        # Suppress loguru logs
        from loguru import logger as loguru_logger
        loguru_logger.remove()
    
    # Run the simulation
    asyncio.run(main())
