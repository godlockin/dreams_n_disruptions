"""Game Engine for Dreams & Disruptions simulator."""
import asyncio
from enum import Enum
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from .persona import Persona
    from .card import Deck, Card
    from .ai_provider.base import AIProvider
    from .player_agent import PlayerAgent
    from .facilitator_agent import FacilitatorAgent


class Phase(Enum):
    """The 4 phases of the game."""
    BUILDING_HYBRID_FUTURES = 1
    FORGING_PATHWAYS = 2
    TRANSCENDING_DISRUPTIONS = 3
    WRAPPING_UP = 4

    def __str__(self) -> str:
        """Return readable phase name."""
        names = {
            1: "情景设置阶段",
            2: "事件响应阶段",
            3: "身份响应阶段",
            4: "总结阶段",
        }
        return names[self.value]


@dataclass
class RoundRecord:
    """Record of a single round."""
    round_number: int
    player_name: str
    player_profile: str  # e.g., "小明 35 岁 中国 软件工程师"
    drawn_card: Optional[dict]  # Card drawn this round (if any)
    card_type: str  # e.g., "事件卡", "身份卡"
    speech: str


@dataclass
class PhaseRecord:
    """Record of a complete phase."""
    phase: Phase
    phase_name: str
    cards_drawn: list[dict]  # All cards drawn in this phase
    rounds: list[RoundRecord]  # All rounds in this phase
    facilitator_summary: str
    expert_commentary: Optional[dict] = None  # NEW: Expert commentary from three perspectives


@dataclass
class GameState:
    """State machine for the game."""
    phase: Phase
    all_speeches: list[str] = field(default_factory=list)
    all_cards_drawn: list[dict] = field(default_factory=dict)
    context_summary: str = ""  # Compressed context from facilitator


class GameEngine:
    """Main game engine implementing the 4-phase state machine.

    Flow:
    Phase 1 (Building Hybrid Futures):
        - Draw 1 scenario archetype card + 1 time horizon card
        - All 8 players speak in order, referencing the cards and their background

    Phase 2 (Forging Pathways):
        - Each player draws 1 driver of change card
        - Each player speaks based on: world setting + previous speeches + their background + their event card

    Phase 3 (Transcending Disruptions):
        - Each player draws 1 leader/movement card
        - Each player speaks based on: all previous context + their identity card

    Phase 4 (Wrapping Up):
        - Final reflections from all players
    """

    def __init__(
        self,
        personas: list["Persona"],
        deck: "Deck",
        ai_provider: "AIProvider",
        topic: str = "AI 对未来工作的影响",  # Default fallback
        enable_expert_commentary: bool = False,  # NEW: Expert commentary flag
    ):
        """Initialize game engine.

        Args:
            personas: List of 8 player personas
            deck: Card deck for drawing
            ai_provider: AI provider for generating responses
            topic: Game topic/theme (default: "AI 对未来工作的影响")
            enable_expert_commentary: If True, enable expert commentary from
                anthropologist, headhunter, and psychologist perspectives
        """
        self.personas = personas
        self.deck = deck
        self.ai_provider = ai_provider
        self.topic = topic
        self.enable_expert_commentary = enable_expert_commentary

        # Initialize game state
        self.state = GameState(
            phase=Phase.BUILDING_HYBRID_FUTURES,
            all_speeches=[],
            all_cards_drawn={},
            context_summary="",
        )

        # Import here to avoid circular imports
        from .player_agent import PlayerAgent
        from .facilitator_agent import FacilitatorAgent

        # Create player agents
        self.player_agents: list[PlayerAgent] = [
            PlayerAgent(persona, ai_provider) for persona in personas
        ]

        # Create facilitator
        self.facilitator = FacilitatorAgent(ai_provider)

        # NEW: Create expert commentator (if enabled)
        self.expert_commentator = None
        if enable_expert_commentary:
            from .expert_commentator import ExpertCommentator
            self.expert_commentator = ExpertCommentator(ai_provider)

    async def run(self) -> dict:
        """Execute complete game flow.

        Returns:
            Dictionary containing full game results
        """
        result = {
            "intro": self._generate_intro(),
            "phases": [],
        }

        # Run each phase
        for phase in Phase:
            self.state.phase = phase
            phase_result = await self._run_phase(phase)
            result["phases"].append(phase_result)

        # Generate final summary
        result["final_summary"] = self.facilitator.generate_final_summary(
            result["phases"]
        )

        return result

    def _generate_intro(self) -> dict:
        """Generate game introduction."""
        return {
            "topic": self.topic,
            "players_count": len(self.personas),
            "personas": [p.to_dict() for p in self.personas],
        }

    async def _run_phase(self, phase: Phase) -> dict:
        """Run a single phase of the game.

        Args:
            phase: The phase to run

        Returns:
            Dictionary containing phase results
        """
        phase_record = PhaseRecord(
            phase=phase,
            phase_name=str(phase),
            cards_drawn=[],
            rounds=[],
            facilitator_summary="",
        )

        # ============ Phase 1: Building Hybrid Futures ============
        if phase == Phase.BUILDING_HYBRID_FUTURES:
            # Draw cards: 1 scenario archetype + 1 time horizon
            scenario_card = self.deck.draw_scenario_archetype()
            time_card = self.deck.draw_time_horizon()

            phase_record.cards_drawn = [
                {"type": "未来设定卡", "card": scenario_card.to_dict()},
                {"type": "时间卡", "card": time_card.to_dict()},
            ]

            self.state.all_cards_drawn["scenario"] = scenario_card.to_dict()
            self.state.all_cards_drawn["time"] = time_card.to_dict()

            # All 8 players speak in order - can be parallelized since all see same cards
            # Use parallel execution for better performance
            phase_cards = phase_record.cards_drawn
            tasks = [
                self._run_round_async(
                    round_number=i + 1,
                    agent=agent,
                    phase=phase,
                    phase_cards=phase_cards,
                )
                for i, agent in enumerate(self.player_agents)
            ]
            round_records = await asyncio.gather(*tasks)
            phase_record.rounds = list(round_records)
            for round_record in round_records:
                self.state.all_speeches.append(round_record.speech)

        # ============ Phase 2: Forging Pathways ============
        elif phase == Phase.FORGING_PATHWAYS:
            # Each player draws their own event card
            # Must be sequential because each player gets a different card
            for i, agent in enumerate(self.player_agents):
                # Draw 1 driver of change card for this player
                event_card = self.deck.draw_drivers_of_change(count=1)[0]

                phase_record.cards_drawn.append({
                    "player": i + 1,
                    "type": "事件卡",
                    "card": event_card.to_dict(),
                })

                self.state.all_cards_drawn[f"event_p{i+1}"] = event_card.to_dict()

                round_record = self._run_round(
                    round_number=i + 1,
                    agent=agent,
                    phase=phase,
                    phase_cards=[{"type": "事件卡", "card": event_card.to_dict()}],
                )
                phase_record.rounds.append(round_record)
                self.state.all_speeches.append(round_record.speech)

        # ============ Phase 3: Transcending Disruptions ============
        elif phase == Phase.TRANSCENDING_DISRUPTIONS:
            # Each player draws their own identity card
            # Must be sequential because each player gets a different card
            for i, agent in enumerate(self.player_agents):
                # Draw 1 leader/movement card for this player
                identity_card = self.deck.draw_leader_or_movement()

                phase_record.cards_drawn.append({
                    "player": i + 1,
                    "type": "身份卡",
                    "card": identity_card.to_dict(),
                })

                self.state.all_cards_drawn[f"identity_p{i+1}"] = identity_card.to_dict()

                round_record = self._run_round(
                    round_number=i + 1,
                    agent=agent,
                    phase=phase,
                    phase_cards=[{"type": "身份卡", "card": identity_card.to_dict()}],
                )
                phase_record.rounds.append(round_record)
                self.state.all_speeches.append(round_record.speech)

        # ============ Phase 4: Wrapping Up ============
        elif phase == Phase.WRAPPING_UP:
            # All players give final reflections, no cards drawn
            # Can be parallelized since no new cards are drawn
            tasks = [
                self._run_round_async(
                    round_number=i + 1,
                    agent=agent,
                    phase=phase,
                    phase_cards=[],
                )
                for i, agent in enumerate(self.player_agents)
            ]
            round_records = await asyncio.gather(*tasks)
            phase_record.rounds = list(round_records)
            for round_record in round_records:
                self.state.all_speeches.append(round_record.speech)

        # Facilitator summarizes this phase
        phase_record.facilitator_summary = self.facilitator.summarize_phase(
            phase,
            [r.speech for r in phase_record.rounds],
            self.state.all_cards_drawn,
        )

        # NEW: Generate expert commentary if enabled
        if self.enable_expert_commentary and self.expert_commentator:
            phase_speeches = [
                {
                    "player": {"name": r.player_name, "profile": r.player_profile},
                    "speech": r.speech,
                }
                for r in phase_record.rounds
            ]
            phase_cards = phase_record.cards_drawn

            # Generate expert commentary (ExpertCommentator methods are async)
            anthropologist = await self.expert_commentator.comment_on_phase(
                "anthropologist", str(phase), phase_speeches, phase_cards
            )
            headhunter = await self.expert_commentator.comment_on_phase(
                "headhunter", str(phase), phase_speeches, phase_cards
            )
            psychologist = await self.expert_commentator.comment_on_phase(
                "psychologist", str(phase), phase_speeches, phase_cards
            )

            phase_record.expert_commentary = {
                "anthropologist": anthropologist,
                "headhunter": headhunter,
                "psychologist": psychologist,
            }

        # Update context summary for next phase
        self.state.context_summary = self.facilitator.compress_context(
            self.state.context_summary,
            phase_record,
        )

        return self._phase_to_dict(phase_record)

    def _run_round(
        self,
        round_number: int,
        agent: "PlayerAgent",
        phase: Phase,
        phase_cards: list[dict],
    ) -> RoundRecord:
        """Run a single round within a phase.

        Args:
            round_number: Round number (1-8)
            agent: Player agent for this round
            phase: Current phase
            phase_cards: Cards drawn for this phase

        Returns:
            RoundRecord with all round information
        """
        # Get speeches from previous rounds in THIS phase
        # (for context within current phase)
        phase_speech_count = len([
            r for r in self.state.all_speeches
            # This is a simplification - in full implementation we'd track phase boundaries
        ])

        # For Phase 2+, also get compressed context from previous phases
        context_summary = self.state.context_summary if round_number > 1 else ""

        speech = agent.generate_speech_v2(
            phase=phase,
            round_number=round_number,
            phase_cards=phase_cards,
            all_cards_drawn=self.state.all_cards_drawn,
            previous_speeches_in_phase=[],  # Will be filled by caller iteratively
            context_summary=context_summary,
        )

        # Build player profile string
        persona = agent.persona
        player_profile = f"{persona.name} {self._get_age_number(persona.age_group)}岁 {persona.country} {persona.occupation}"

        # Determine card type for this round
        card_type_map = {
            Phase.BUILDING_HYBRID_FUTURES: "设定卡",
            Phase.FORGING_PATHWAYS: "事件卡",
            Phase.TRANSCENDING_DISRUPTIONS: "身份卡",
            Phase.WRAPPING_UP: "无",
        }

        drawn_card = phase_cards[0]["card"] if phase_cards else None
        card_type = phase_cards[0]["type"] if phase_cards else "无"

        return RoundRecord(
            round_number=round_number,
            player_name=persona.name,
            player_profile=player_profile,
            drawn_card=drawn_card,
            card_type=card_type,
            speech=speech,
        )

    async def _run_round_async(
        self,
        round_number: int,
        agent: "PlayerAgent",
        phase: Phase,
        phase_cards: list[dict],
    ) -> RoundRecord:
        """Run a single round within a phase asynchronously.

        Args:
            round_number: Round number (1-8)
            agent: Player agent for this round
            phase: Current phase
            phase_cards: Cards drawn for this phase

        Returns:
            RoundRecord with all round information
        """
        # For Phase 2+, also get compressed context from previous phases
        context_summary = self.state.context_summary if round_number > 1 else ""

        # Generate speech asynchronously
        speech = await agent.generate_speech_v2_async(
            phase=phase,
            round_number=round_number,
            phase_cards=phase_cards,
            all_cards_drawn=self.state.all_cards_drawn,
            previous_speeches_in_phase=[],  # No context dependency for parallel exec
            context_summary=context_summary,
        )

        # Build player profile string
        persona = agent.persona
        player_profile = f"{persona.name} {self._get_age_number(persona.age_group)}岁 {persona.country} {persona.occupation}"

        # Determine card type for this round
        drawn_card = phase_cards[0]["card"] if phase_cards else None
        card_type = phase_cards[0]["type"] if phase_cards else "无"

        return RoundRecord(
            round_number=round_number,
            player_name=persona.name,
            player_profile=player_profile,
            drawn_card=drawn_card,
            card_type=card_type,
            speech=speech,
        )

    def _get_age_number(self, age_group: str) -> str:
        """Convert age group to approximate number for profile."""
        mapping = {
            "18-25 岁": "22",
            "26-35 岁": "30",
            "36-50 岁": "42",
            "51-65 岁": "58",
            "65 岁以上": "70",
        }
        return mapping.get(age_group, "35")

    def _phase_to_dict(self, record: PhaseRecord) -> dict:
        """Convert PhaseRecord to dictionary."""
        result = {
            "phase": str(record.phase),
            "phase_name": record.phase_name,
            "cards_drawn": record.cards_drawn,
            "rounds": [
                {
                    "round_number": r.round_number,
                    "player": {
                        "name": r.player_name,
                        "profile": r.player_profile,
                    },
                    "drawn_card": r.drawn_card,
                    "card_type": r.card_type,
                    "speech": r.speech,
                }
                for r in record.rounds
            ],
            "facilitator_summary": record.facilitator_summary,
        }
        # Include expert commentary if available
        if record.expert_commentary:
            result["expert_commentary"] = record.expert_commentary
        return result
