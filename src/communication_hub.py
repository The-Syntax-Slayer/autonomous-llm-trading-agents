"""
Communication Hub module for inter-agent communication and coordination.

This module provides messaging, event broadcasting, and coordination
mechanisms for trading agents to share information and coordinate actions.
"""

import asyncio
import json
import uuid
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Callable

from loguru import logger
from pydantic import BaseModel, ConfigDict
from typing import ClassVar


class MessageType(Enum):
    """Types of inter-agent messages."""
    MARKET_ALERT = "market_alert"
    TRADE_SIGNAL = "trade_signal"
    RISK_WARNING = "risk_warning"
    RESEARCH_UPDATE = "research_update"
    COORDINATION_REQUEST = "coordination_request"
    COORDINATION_RESPONSE = "coordination_response"
    SYSTEM_BROADCAST = "system_broadcast"
    AGENT_STATUS = "agent_status"


class MessagePriority(Enum):
    """Message priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class Message(BaseModel):
    """Represents a message between agents."""
    message_id: str
    sender_id: str
    recipient_id: Optional[str] = None  # None for broadcast
    message_type: MessageType
    priority: MessagePriority
    subject: str
    content: Dict[str, Any]
    timestamp: datetime
    expires_at: Optional[datetime] = None
    requires_response: bool = False
    in_response_to: Optional[str] = None
    
    model_config: ClassVar = ConfigDict(use_enum_values=True)


class MessageHandler:
    """Base class for message handlers."""
    
    def __init__(self, agent_id: str):
        self.agent_id = agent_id
    
    async def handle_message(self, message: Message) -> Optional[Message]:
        """Handle an incoming message. Return response if needed."""
        raise NotImplementedError


class Channel:
    """Represents a communication channel."""
    
    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
        self.subscribers: Set[str] = set()
        self.message_history: List[Message] = []
        self.is_active = True
        self.created_at = datetime.now()
    
    def subscribe(self, agent_id: str) -> None:
        """Subscribe an agent to this channel."""
        self.subscribers.add(agent_id)
        logger.debug(f"Agent {agent_id} subscribed to channel {self.name}")
    
    def unsubscribe(self, agent_id: str) -> None:
        """Unsubscribe an agent from this channel."""
        self.subscribers.discard(agent_id)
        logger.debug(f"Agent {agent_id} unsubscribed from channel {self.name}")
    
    def add_message(self, message: Message) -> None:
        """Add a message to the channel history."""
        self.message_history.append(message)
        
        # Keep only last 1000 messages to prevent memory issues
        if len(self.message_history) > 1000:
            self.message_history = self.message_history[-1000:]
    
    def get_recent_messages(self, count: int = 50) -> List[Message]:
        """Get recent messages from the channel."""
        return self.message_history[-count:]


class CommunicationHub:
    """
    Central communication hub for inter-agent messaging.
    
    Provides:
    - Message routing and delivery
    - Channel-based communication
    - Event broadcasting
    - Message persistence and history
    - Coordination protocols
    """
    
    def __init__(self):
        """Initialize the communication hub."""
        self.is_running = False
        
        # Message routing
        self.message_handlers: Dict[str, MessageHandler] = {}
        self.message_queue: asyncio.Queue = asyncio.Queue()
        self.pending_responses: Dict[str, asyncio.Future] = {}
        
        # Channels
        self.channels: Dict[str, Channel] = {}
        self.agent_subscriptions: Dict[str, Set[str]] = {}  # agent_id -> channel_names
        
        # Message history and analytics
        self.message_history: List[Message] = []
        self.message_stats: Dict[str, int] = {}
        
        # Setup default channels
        self._setup_default_channels()
        
        logger.info("Communication Hub initialized")
    
    def _setup_default_channels(self) -> None:
        """Set up default communication channels."""
        default_channels = [
            ("market_data", "Real-time market data and alerts"),
            ("trade_signals", "Trading signals and recommendations"),
            ("risk_alerts", "Risk management alerts and warnings"),
            ("research", "Research updates and analysis"),
            ("coordination", "Agent coordination and workflow"),
            ("system", "System-wide announcements and status"),
        ]
        
        for name, description in default_channels:
            self.create_channel(name, description)
    
    async def start(self) -> None:
        """Start the communication hub."""
        if self.is_running:
            logger.warning("Communication Hub already running")
            return
        
        self.is_running = True
        
        # Start message processing loop
        asyncio.create_task(self._message_processing_loop())
        asyncio.create_task(self._cleanup_loop())
        
        logger.info("Communication Hub started")
    
    async def stop(self) -> None:
        """Stop the communication hub."""
        self.is_running = False
        logger.info("Communication Hub stopped")
    
    def register_agent(self, agent_id: str, handler: MessageHandler) -> None:
        """Register an agent and its message handler."""
        self.message_handlers[agent_id] = handler
        self.agent_subscriptions[agent_id] = set()
        
        # Auto-subscribe to system channel
        self.subscribe_to_channel(agent_id, "system")
        
        logger.info(f"Registered agent {agent_id}")
    
    def unregister_agent(self, agent_id: str) -> None:
        """Unregister an agent."""
        if agent_id in self.message_handlers:
            del self.message_handlers[agent_id]
        
        # Unsubscribe from all channels
        if agent_id in self.agent_subscriptions:
            for channel_name in self.agent_subscriptions[agent_id].copy():
                self.unsubscribe_from_channel(agent_id, channel_name)
            del self.agent_subscriptions[agent_id]
        
        logger.info(f"Unregistered agent {agent_id}")
    
    def create_channel(self, name: str, description: str = "") -> None:
        """Create a new communication channel."""
        if name in self.channels:
            logger.warning(f"Channel {name} already exists")
            return
        
        self.channels[name] = Channel(name, description)
        logger.info(f"Created channel: {name}")
    
    def subscribe_to_channel(self, agent_id: str, channel_name: str) -> None:
        """Subscribe an agent to a channel."""
        if channel_name not in self.channels:
            raise ValueError(f"Channel {channel_name} does not exist")
        
        if agent_id not in self.agent_subscriptions:
            self.agent_subscriptions[agent_id] = set()
        
        self.channels[channel_name].subscribe(agent_id)
        self.agent_subscriptions[agent_id].add(channel_name)
    
    def unsubscribe_from_channel(self, agent_id: str, channel_name: str) -> None:
        """Unsubscribe an agent from a channel."""
        if channel_name in self.channels:
            self.channels[channel_name].unsubscribe(agent_id)
        
        if agent_id in self.agent_subscriptions:
            self.agent_subscriptions[agent_id].discard(channel_name)
    
    async def send_message(
        self,
        sender_id: str,
        recipient_id: Optional[str],
        message_type: MessageType,
        subject: str,
        content: Dict[str, Any],
        priority: MessagePriority = MessagePriority.NORMAL,
        channel: Optional[str] = None,
        requires_response: bool = False,
        expires_in_minutes: Optional[int] = None,
        in_response_to: Optional[str] = None
    ) -> str:
        """
        Send a message to another agent or broadcast to a channel.
        
        Returns:
            Message ID
        """
        message_id = str(uuid.uuid4())
        
        expires_at = None
        if expires_in_minutes:
            expires_at = datetime.now() + timedelta(minutes=expires_in_minutes)
        
        message = Message(
            message_id=message_id,
            sender_id=sender_id,
            recipient_id=recipient_id,
            message_type=message_type,
            priority=priority,
            subject=subject,
            content=content,
            timestamp=datetime.now(),
            expires_at=expires_at,
            requires_response=requires_response,
            in_response_to=in_response_to
        )
        
        # Add to message queue for processing
        await self.message_queue.put((message, channel))
        
        # Store in history
        self.message_history.append(message)
        self._update_message_stats(message_type.value)
        
        logger.debug(f"Queued message {message_id} from {sender_id}")
        
        # If response required, set up future
        if requires_response:
            self.pending_responses[message_id] = asyncio.Future()
        
        return message_id
    
    async def wait_for_response(self, message_id: str, timeout: float = 30.0) -> Optional[Message]:
        """Wait for a response to a message."""
        if message_id not in self.pending_responses:
            return None
        
        try:
            response = await asyncio.wait_for(
                self.pending_responses[message_id],
                timeout=timeout
            )
            return response
        except asyncio.TimeoutError:
            logger.warning(f"Timeout waiting for response to message {message_id}")
            return None
        finally:
            if message_id in self.pending_responses:
                del self.pending_responses[message_id]
    
    async def send_response(
        self,
        sender_id: str,
        original_message: Message,
        response_content: Dict[str, Any]
    ) -> str:
        """Send a response to a message."""
        return await self.send_message(
            sender_id=sender_id,
            recipient_id=original_message.sender_id,
            message_type=MessageType.COORDINATION_RESPONSE,
            subject=f"Re: {original_message.subject}",
            content=response_content,
            priority=original_message.priority,
            in_response_to=original_message.message_id
        )
    
    async def broadcast_to_channel(
        self,
        sender_id: str,
        channel_name: str,
        message_type: MessageType,
        subject: str,
        content: Dict[str, Any],
        priority: MessagePriority = MessagePriority.NORMAL
    ) -> str:
        """Broadcast a message to all subscribers of a channel."""
        return await self.send_message(
            sender_id=sender_id,
            recipient_id=None,  # Broadcast
            message_type=message_type,
            subject=subject,
            content=content,
            priority=priority,
            channel=channel_name
        )
    
    async def _message_processing_loop(self) -> None:
        """Main message processing loop."""
        while self.is_running:
            try:
                # Get message from queue
                message, channel = await self.message_queue.get()
                
                # Check if message has expired
                if message.expires_at and datetime.now() > message.expires_at:
                    logger.debug(f"Message {message.message_id} expired, skipping")
                    continue
                
                # Route message
                await self._route_message(message, channel)
                
            except Exception as e:
                logger.error(f"Error in message processing loop: {e}")
                await asyncio.sleep(0.1)
    
    async def _route_message(self, message: Message, channel: Optional[str]) -> None:
        """Route a message to its destination(s)."""
        recipients = []
        
        if message.recipient_id:
            # Direct message
            recipients = [message.recipient_id]
        elif channel:
            # Channel broadcast
            if channel in self.channels:
                recipients = list(self.channels[channel].subscribers)
                self.channels[channel].add_message(message)
        else:
            # Global broadcast
            recipients = list(self.message_handlers.keys())
        
        # Deliver to recipients
        for recipient_id in recipients:
            if recipient_id != message.sender_id:  # Don't send to sender
                await self._deliver_message(message, recipient_id)
    
    async def _deliver_message(self, message: Message, recipient_id: str) -> None:
        """Deliver a message to a specific agent."""
        if recipient_id not in self.message_handlers:
            logger.warning(f"No handler for agent {recipient_id}")
            return
        
        try:
            handler = self.message_handlers[recipient_id]
            response = await handler.handle_message(message)
            
            # If agent sent a response and original message required one
            if response and message.requires_response:
                # Fulfill the pending response future
                if message.message_id in self.pending_responses:
                    self.pending_responses[message.message_id].set_result(response)
            
            logger.debug(f"Delivered message {message.message_id} to {recipient_id}")
            
        except Exception as e:
            logger.error(f"Error delivering message to {recipient_id}: {e}")
    
    async def _cleanup_loop(self) -> None:
        """Cleanup expired messages and old data."""
        while self.is_running:
            try:
                now = datetime.now()
                
                # Clean up expired pending responses
                expired_responses = [
                    msg_id for msg_id, future in self.pending_responses.items()
                    if future.done() or (now - datetime.now()).total_seconds() > 300  # 5 minutes
                ]
                
                for msg_id in expired_responses:
                    if not self.pending_responses[msg_id].done():
                        self.pending_responses[msg_id].cancel()
                    del self.pending_responses[msg_id]
                
                # Clean up old message history (keep last 10000 messages)
                if len(self.message_history) > 10000:
                    self.message_history = self.message_history[-10000:]
                
                await asyncio.sleep(300)  # Run every 5 minutes
                
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
                await asyncio.sleep(60)
    
    def _update_message_stats(self, message_type: str) -> None:
        """Update message statistics."""
        self.message_stats[message_type] = self.message_stats.get(message_type, 0) + 1
    
    def get_agent_messages(self, agent_id: str, count: int = 50) -> List[Dict[str, Any]]:
        """Get recent messages for an agent."""
        agent_messages = []
        
        for message in reversed(self.message_history[-1000:]):  # Check last 1000 messages
            if (message.recipient_id == agent_id or 
                message.sender_id == agent_id or 
                message.recipient_id is None):  # Include broadcasts
                
                agent_messages.append(message.model_dump())
                
                if len(agent_messages) >= count:
                    break
        
        return agent_messages
    
    def get_channel_messages(self, channel_name: str, count: int = 50) -> List[Dict[str, Any]]:
        """Get recent messages from a channel."""
        if channel_name not in self.channels:
            return []
        
        recent_messages = self.channels[channel_name].get_recent_messages(count)
        return [msg.model_dump() for msg in recent_messages]
    
    async def coordinate_agents(
        self,
        coordinator_id: str,
        agent_ids: List[str],
        coordination_type: str,
        coordination_data: Dict[str, Any],
        timeout: float = 30.0
    ) -> Dict[str, Any]:
        """
        Coordinate a group of agents for a specific task.
        
        Args:
            coordinator_id: ID of the coordinating agent
            agent_ids: List of agents to coordinate
            coordination_type: Type of coordination (e.g., "trade_approval", "risk_check")
            coordination_data: Data needed for coordination
            timeout: Timeout for coordination
            
        Returns:
            Coordination results from all agents
        """
        coordination_id = str(uuid.uuid4())
        responses = {}
        
        # Send coordination requests to all agents
        request_futures = []
        for agent_id in agent_ids:
            message_id = await self.send_message(
                sender_id=coordinator_id,
                recipient_id=agent_id,
                message_type=MessageType.COORDINATION_REQUEST,
                subject=f"Coordination Request: {coordination_type}",
                content={
                    "coordination_id": coordination_id,
                    "coordination_type": coordination_type,
                    "data": coordination_data,
                    "participating_agents": agent_ids,
                },
                requires_response=True
            )
            
            request_futures.append((agent_id, message_id))
        
        # Wait for responses
        for agent_id, message_id in request_futures:
            try:
                response = await self.wait_for_response(message_id, timeout)
                if response:
                    responses[agent_id] = response.content
                else:
                    responses[agent_id] = {"status": "timeout"}
            except Exception as e:
                logger.error(f"Error getting coordination response from {agent_id}: {e}")
                responses[agent_id] = {"status": "error", "error": str(e)}
        
        logger.info(f"Coordination {coordination_id} completed with {len(responses)} responses")
        
        return {
            "coordination_id": coordination_id,
            "coordination_type": coordination_type,
            "participants": agent_ids,
            "responses": responses,
            "completed_at": datetime.now(),
        }
    
    def get_hub_status(self) -> Dict[str, Any]:
        """Get communication hub status."""
        return {
            "is_running": self.is_running,
            "registered_agents": len(self.message_handlers),
            "active_channels": len(self.channels),
            "total_messages": len(self.message_history),
            "pending_responses": len(self.pending_responses),
            "message_stats": self.message_stats,
            "channels": {
                name: {
                    "subscribers": len(channel.subscribers),
                    "messages": len(channel.message_history),
                    "is_active": channel.is_active,
                }
                for name, channel in self.channels.items()
            },
            "agent_subscriptions": {
                agent_id: list(channels)
                for agent_id, channels in self.agent_subscriptions.items()
            }
        }
