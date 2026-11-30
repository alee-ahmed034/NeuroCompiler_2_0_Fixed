"""Basic Block representation and partitioning algorithm for Three-Address Code (TAC)."""

from typing import List, Optional, Dict, Any, Set
from app.compiler.ir.instruction import IRInstruction, IROpcode


class BasicBlock:
    """Represents a sequence of instructions with single entry and single exit."""

    def __init__(self, block_id: int, label: Optional[str] = None):
        self.block_id: int = block_id
        self.label: Optional[str] = label
        self.instructions: List[IRInstruction] = []
        self.predecessors: Set[int] = set()
        self.successors: Set[int] = set()

    def add_instruction(self, instr: IRInstruction) -> None:
        """Append an instruction to the basic block."""
        self.instructions.append(instr)
        if self.label is None and instr.opcode == IROpcode.LABEL:
            self.label = instr.label

    def first_instruction(self) -> Optional[IRInstruction]:
        """Return the leader instruction of this basic block."""
        return self.instructions[0] if self.instructions else None

    def last_instruction(self) -> Optional[IRInstruction]:
        """Return the terminating instruction of this basic block."""
        return self.instructions[-1] if self.instructions else None

    @property
    def name(self) -> str:
        """Return friendly identifier for the block, e.g., 'B1'."""
        return f"B{self.block_id}"

    def to_tac(self) -> str:
        """Render instructions within this basic block in TAC format."""
        return "\n".join(instr.to_tac() for instr in self.instructions)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize basic block for API delivery and graph visualizers."""
        return {
            "id": self.name,
            "block_id": self.block_id,
            "label": self.label,
            "instruction_count": len(self.instructions),
            "instructions": [instr.to_dict() for instr in self.instructions],
            "tac_lines": [instr.to_tac() for instr in self.instructions],
            "predecessors": sorted(list(self.predecessors)),
            "successors": sorted(list(self.successors)),
        }

    def __repr__(self) -> str:
        label_str = f" ({self.label})" if self.label else ""
        return f"<BasicBlock {self.name}{label_str}: {len(self.instructions)} instrs>"


class BasicBlockBuilder:
    """Partitions a linear stream of IR instructions into Basic Blocks using leader identification."""

    @classmethod
    def partition(cls, instructions: List[IRInstruction]) -> List[BasicBlock]:
        """Partition instructions into a list of Basic Blocks.

        Standard Leader Rules:
        1. The first instruction is a leader.
        2. Any instruction that is a target of a jump (i.e. LABEL) is a leader.
        3. Any FUNCTION_BEGIN or FUNCTION_END instruction is a leader.
        4. Any instruction immediately following a JUMP, CONDITIONAL_JUMP, or RETURN is a leader.
        """
        if not instructions:
            return []

        leaders: Set[int] = set()
        leaders.add(0)  # Rule 1: First instruction is always a leader

        for idx, instr in enumerate(instructions):
            # Rule 2 & 3: Target of a jump or function boundary
            if instr.opcode in (IROpcode.LABEL, IROpcode.FUNCTION_BEGIN, IROpcode.FUNCTION_END):
                leaders.add(idx)

            # Rule 4: Instruction immediately following a branch or return
            if instr.opcode in (IROpcode.JUMP, IROpcode.CONDITIONAL_JUMP, IROpcode.RETURN):
                if idx + 1 < len(instructions):
                    leaders.add(idx + 1)

        sorted_leaders = sorted(list(leaders))
        blocks: List[BasicBlock] = []

        for b_idx, leader_pos in enumerate(sorted_leaders):
            next_leader_pos = sorted_leaders[b_idx + 1] if b_idx + 1 < len(sorted_leaders) else len(instructions)
            block = BasicBlock(block_id=b_idx + 1)
            for i in range(leader_pos, next_leader_pos):
                block.add_instruction(instructions[i])
            if block.instructions:
                blocks.append(block)

        return blocks
