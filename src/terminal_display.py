"""
Beautiful terminal display for trading simulation results.
Uses Rich library for tables, colors, and formatting.
"""

from typing import Dict, Any, List, Optional
from contextlib import contextmanager
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.text import Text
from rich.live import Live
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.status import Status
from rich import box
from datetime import datetime


class TerminalDisplay:
    """Handles all terminal output with beautiful formatting."""
    
    def __init__(self):
        self.console = Console()
        self._active_status: Optional[Status] = None
    
    def show_banner(self):
        """Display welcome banner."""
        banner = """
[bold cyan]╔══════════════════════════════════════════════════════════════╗[/bold cyan]
[bold cyan]║[/bold cyan]  [bold white]🤖 LLM-Powered Autonomous Trading Agents Simulation[/bold white]  [bold cyan]║[/bold cyan]
[bold cyan]╚══════════════════════════════════════════════════════════════╝[/bold cyan]
        """
        self.console.print(banner)
    
    def show_initialization_progress(self):
        """Show initialization progress."""
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console
        ) as progress:
            task = progress.add_task("[cyan]Initializing trading environment...", total=None)
            return progress, task

    @contextmanager
    def status_spinner(self, message: str, spinner: str = "dots"):
        """Display a persistent status spinner while work is in progress."""
        styled_message = f"[bold cyan]{message}[/bold cyan]"
        with self.console.status(styled_message, spinner=spinner) as status:
            self._active_status = status
            try:
                yield status
            finally:
                self._active_status = None

    def update_status(self, message: str):
        """Update the current status spinner message."""
        styled_message = f"[bold cyan]{message}[/bold cyan]"
        if self._active_status:
            self._active_status.update(styled_message)
        else:
            self.show_info(message)

    def show_round_timings(self, round_num: int, metrics: Dict[str, float]):
        """Display timing metrics for a simulation round."""
        if not metrics:
            return

        table = Table(
            title=f"[bold cyan]⏱️ Round {round_num} Timing Metrics[/bold cyan]",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold magenta"
        )

        table.add_column("Phase", style="cyan", justify="left")
        table.add_column("Duration (s)", style="green", justify="right")

        display_order = [
            ("data_prep_s", "Market & Portfolio Prep"),
            ("agent_coordination_s", "Agent Coordination"),
            ("trade_processing_s", "Trade Processing"),
            ("broadcast_s", "Broadcast Updates"),
            ("round_total_s", "Round Execution"),
            ("cooldown_s", "Inter-round Cooldown"),
        ]

        for key, label in display_order:
            if key in metrics and metrics[key] is not None:
                table.add_row(label, f"{metrics[key]:.2f}")

        if len(table.rows) == 0:
            return

        self.console.print(table)
    
    def show_market_prices(self, prices: Dict[str, float], price_changes: Dict[str, float]):
        """Display market prices in a beautiful table."""
        table = Table(
            title="[bold cyan]📈 Current Market Prices[/bold cyan]",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold magenta"
        )
        
        table.add_column("Symbol", style="cyan", justify="left")
        table.add_column("Price", style="green", justify="right")
        table.add_column("Change", justify="right")
        table.add_column("Change %", justify="right")
        
        for symbol, price in sorted(prices.items()):
            change = price_changes.get(symbol, 0)
            change_pct = change * 100
            
            # Color based on change
            if change > 0:
                change_style = "green"
                arrow = "↑"
            elif change < 0:
                change_style = "red"
                arrow = "↓"
            else:
                change_style = "yellow"
                arrow = "→"
            
            table.add_row(
                f"[bold]{symbol}[/bold]",
                f"${price:.2f}",
                f"[{change_style}]{arrow} ${abs(change * price):.2f}[/{change_style}]",
                f"[{change_style}]{change_pct:+.1f}%[/{change_style}]"
            )
        
        self.console.print(table)
    
    def show_portfolio_summary(self, portfolio_data: Dict[str, Any], prices: Dict[str, float]):
        """Display portfolio summary with positions."""
        perf = portfolio_data["performance"]
        
        # Performance metrics panel
        metrics_text = f"""
[bold]Portfolio Value:[/bold] [green]${perf['current_value']:,.2f}[/green]
[bold]Total P&L:[/bold] {"[green]" if perf['total_pnl'] >= 0 else "[red]"}${perf['total_pnl']:,.2f}{"[/green]" if perf['total_pnl'] >= 0 else "[/red]"}
[bold]Return:[/bold] {"[green]" if perf['total_return_pct'] >= 0 else "[red]"}{perf['total_return_pct']:+.2f}%{"[/green]" if perf['total_return_pct'] >= 0 else "[/red]"}
[bold]Cash Position:[/bold] ${perf['cash_position']:,.2f} ({perf['cash_percentage']:.1f}%)
[bold]Total Trades:[/bold] {perf['total_trades']}
        """
        
        panel = Panel(
            metrics_text.strip(),
            title="[bold yellow]💰 Portfolio Performance[/bold yellow]",
            border_style="yellow",
            box=box.DOUBLE
        )
        self.console.print(panel)
        
        # Positions table
        positions = portfolio_data.get("positions", {})
        active_positions = {k: v for k, v in positions.items() if v["quantity"] != 0}
        
        if active_positions:
            pos_table = Table(
                title="[bold cyan]📊 Active Positions[/bold cyan]",
                box=box.ROUNDED,
                show_header=True,
                header_style="bold magenta"
            )
            
            pos_table.add_column("Symbol", style="cyan", justify="left")
            pos_table.add_column("Quantity", style="white", justify="right")
            pos_table.add_column("Avg Price", style="white", justify="right")
            pos_table.add_column("Current Price", style="white", justify="right")
            pos_table.add_column("Position Value", style="green", justify="right")
            pos_table.add_column("P&L", justify="right")
            pos_table.add_column("Return %", justify="right")
            
            for symbol, pos in sorted(active_positions.items()):
                current_price = prices.get(symbol, pos['average_price'])
                pnl = pos['total_pnl']
                return_pct = (pnl / (pos['average_price'] * pos['quantity'])) * 100 if pos['quantity'] > 0 else 0
                
                pnl_style = "green" if pnl >= 0 else "red"
                
                pos_table.add_row(
                    f"[bold]{symbol}[/bold]",
                    f"{pos['quantity']:,}",
                    f"${pos['average_price']:.2f}",
                    f"${current_price:.2f}",
                    f"${current_price * pos['quantity']:,.2f}",
                    f"[{pnl_style}]${pnl:,.2f}[/{pnl_style}]",
                    f"[{pnl_style}]{return_pct:+.2f}%[/{pnl_style}]"
                )
            
            self.console.print(pos_table)
    
    def show_agent_decisions(self, agent_results: Dict[str, Any], agent_names: Dict[str, str] = None):
        """Display agent decisions in a table with full reasoning.
        
        Args:
            agent_results: Dictionary of agent results
            agent_names: Optional dictionary mapping agent_id to agent_name
        """
        table = Table(
            title="[bold cyan]🤖 Agent Decisions & Reasoning[/bold cyan]",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold magenta",
            show_lines=True  # Show lines between rows for better readability
        )
        
        table.add_column("Agent", style="cyan", justify="left", width=22)
        table.add_column("Decision & Reasoning", style="white", justify="left", width=80)
        table.add_column("Confidence", justify="center", width=10)
        
        for agent_id, result in agent_results.items():
            # Get agent name from provided mapping or extract from ID
            if agent_names and agent_id in agent_names:
                agent_name = agent_names[agent_id]
            else:
                # Fallback: try to extract name from ID or use the result
                agent_name = agent_id.split('-')[0] if '-' in agent_id else agent_id
            
            if result.get("success"):
                decision = result.get("decision", {})
                reasoning = decision.get("reasoning", "No reasoning provided")
                confidence = decision.get("confidence", 0)
                
                # Don't truncate - show full reasoning for better understanding
                # Add line breaks for very long text to improve readability
                if len(reasoning) > 200:
                    # Break into multiple lines at sentence boundaries
                    words = reasoning.split('. ')
                    formatted_reasoning = '.\n'.join(words)
                else:
                    formatted_reasoning = reasoning
                
                # Color confidence based on level
                if confidence >= 0.8:
                    conf_style = "green"
                    conf_emoji = "✅"
                elif confidence >= 0.6:
                    conf_style = "yellow"
                    conf_emoji = "⚠️"
                else:
                    conf_style = "red"
                    conf_emoji = "❌"
                
                table.add_row(
                    f"[bold]{agent_name}[/bold]",
                    formatted_reasoning,
                    f"[{conf_style}]{conf_emoji}\n{confidence:.0%}[/{conf_style}]"
                )
            else:
                error = result.get('error', 'Unknown error')
                table.add_row(
                    f"[bold]{agent_name}[/bold]",
                    f"[red]ERROR: {error}[/red]",
                    "[red]❌\nN/A[/red]"
                )
        
        self.console.print(table)
    
    def show_round_header(self, round_num: int, total_rounds: int):
        """Display round header."""
        header = f"""
[bold cyan]═══════════════════════════════════════════════════════════[/bold cyan]
[bold white]                    ROUND {round_num} / {total_rounds}[/bold white]
[bold cyan]═══════════════════════════════════════════════════════════[/bold cyan]
        """
        self.console.print(header)
    
    def show_trade_execution(self, action: str, quantity: int, symbol: str, price: float):
        """Display trade execution with emoji."""
        total = quantity * price
        action_upper = action.upper()
        
        if action_upper == "BUY":
            emoji = "📈"
            color = "green"
        elif action_upper == "SELL":
            emoji = "📉"
            color = "red"
        else:
            emoji = "⏸️"
            color = "yellow"
        
        trade_text = f"{emoji} [{color}][bold]{action_upper}[/bold][/{color}] {quantity:,} shares of [cyan]{symbol}[/cyan] @ ${price:.2f} = [bold]${total:,.2f}[/bold]"
        
        panel = Panel(
            trade_text,
            border_style=color,
            box=box.HEAVY
        )
        self.console.print(panel)
    
    def show_final_results(self, portfolio_summary: Dict[str, Any], agent_list: List[Dict], 
                          hub_status: Dict[str, Any], market_stats: Dict[str, Any]):
        """Display comprehensive final results."""
        self.console.print("\n")
        self.console.print("[bold cyan]" + "="*80 + "[/bold cyan]")
        self.console.print("[bold white]                        FINAL SIMULATION RESULTS[/bold white]")
        self.console.print("[bold cyan]" + "="*80 + "[/bold cyan]\n")
        
        # Overall performance
        total_value = 0
        total_pnl = 0
        
        for portfolio_id, portfolio_data in portfolio_summary["portfolios"].items():
            perf = portfolio_data["performance"]
            total_value += perf["current_value"]
            total_pnl += perf["total_pnl"]
        
        # Overall metrics panel
        overall_text = f"""
[bold]Total Portfolio Value:[/bold] [green]${total_value:,.2f}[/green]
[bold]Total P&L:[/bold] {"[green]" if total_pnl >= 0 else "[red]"}${total_pnl:,.2f}{"[/green]" if total_pnl >= 0 else "[/red]"}
[bold]Overall Return:[/bold] {"[green]" if total_pnl >= 0 else "[red]"}{(total_pnl / 1000000) * 100:+.2f}%{"[/green]" if total_pnl >= 0 else "[/red]"}
        """
        
        self.console.print(Panel(
            overall_text.strip(),
            title="[bold yellow]🎯 Overall Performance[/bold yellow]",
            border_style="yellow",
            box=box.DOUBLE
        ))
        
        # Individual portfolios
        for portfolio_id, portfolio_data in portfolio_summary["portfolios"].items():
            self.show_portfolio_summary(portfolio_data, market_stats.get("prices", {}))
        
        # Agent statistics
        agent_table = Table(
            title="[bold cyan]🤖 Agent Performance Summary[/bold cyan]",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold magenta"
        )
        
        agent_table.add_column("Agent Name", style="cyan", justify="left")
        agent_table.add_column("Type", style="white", justify="left")
        agent_table.add_column("Decisions", style="green", justify="right")
        agent_table.add_column("State", justify="center")
        
        for agent in agent_list:
            state_emoji = "✅" if agent['state'] == 'active' else "❌"
            agent_table.add_row(
                f"[bold]{agent['name']}[/bold]",
                agent['type'],
                str(agent['decisions_made']),
                f"{state_emoji} {agent['state']}"
            )
        
        self.console.print(agent_table)
        
        # Communication stats
        comm_text = f"""
[bold]Messages Exchanged:[/bold] {hub_status.get('messages_processed', 0)}
[bold]Active Channels:[/bold] {hub_status.get('active_channels', 0)}
[bold]Registered Agents:[/bold] {hub_status.get('registered_agents', 0)}
        """
        
        self.console.print(Panel(
            comm_text.strip(),
            title="[bold cyan]📡 Communication Statistics[/bold cyan]",
            border_style="cyan",
            box=box.ROUNDED
        ))
        
        # Success message
        self.console.print("\n[bold green]✅ Simulation completed successfully![/bold green]")
        self.console.print("[bold yellow]👋 Goodbye![/bold yellow]\n")
    
    def show_error(self, error_msg: str):
        """Display error message."""
        self.console.print(f"\n[bold red]❌ Error:[/bold red] {error_msg}\n")
    
    def show_info(self, message: str):
        """Display info message."""
        self.console.print(f"[cyan]ℹ️  {message}[/cyan]")
    
    def show_success(self, message: str):
        """Display success message."""
        self.console.print(f"[green]✅ {message}[/green]")
