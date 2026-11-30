"""Control Flow Graph (CFG) representation and construction from Basic Blocks."""

from typing import List, Dict, Optional, Any, Set
from dataclasses import dataclass
from app.compiler.ir.instruction import IROpcode
from app.compiler.optimization.basic_block import BasicBlock


@dataclass
class CFGEdge:
    """Represents a directed control-flow transfer between two Basic Blocks."""
    from_block: str
    to_block: str
    edge_type: str  # 'fall_through', 'jump', 'branch_taken', 'branch_not_taken'
    condition_value: Optional[str] = None  # e.g., 'true', 'false', or label annotation

    def to_dict(self) -> Dict[str, Any]:
        """Convert edge to dictionary for JSON serialization."""
        return {
            "from_block": self.from_block,
            "to_block": self.to_block,
            "edge_type": self.edge_type,
            "condition_value": self.condition_value,
        }


class ControlFlowGraph:
    """Directed Control Flow Graph (CFG) over Basic Blocks."""

    def __init__(self):
        self.blocks: List[BasicBlock] = []
        self.edges: List[CFGEdge] = []
        self.entry_block: Optional[str] = None
        self.exit_blocks: List[str] = []
        self.label_to_block: Dict[str, BasicBlock] = {}
        self.unresolved_targets: List[str] = []

    def get_block_by_name(self, name: str) -> Optional[BasicBlock]:
        """Lookup basic block by its name, e.g. 'B1'."""
        for b in self.blocks:
            if b.name == name:
                return b
        return None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize CFG structure for API response and React Flow visualizers."""
        return {
            "nodes": [block.to_dict() for block in self.blocks],
            "edges": [edge.to_dict() for edge in self.edges],
            "entry_block": self.entry_block,
            "exit_blocks": self.exit_blocks,
            "total_nodes": len(self.blocks),
            "total_edges": len(self.edges),
            "unresolved_targets": self.unresolved_targets,
        }


class CFGBuilder:
    """Constructs a Control Flow Graph (CFG) from a partitioned list of Basic Blocks."""

    @classmethod
    def build(cls, blocks: List[BasicBlock], validate_targets: bool = True) -> ControlFlowGraph:
        """Construct the CFG, connect edges, and establish predecessor/successor relationships."""
        cfg = ControlFlowGraph()
        cfg.blocks = blocks

        if not blocks:
            return cfg

        cfg.entry_block = blocks[0].name

        # Step 1: Map labels to their containing basic blocks
        for block in blocks:
            for instr in block.instructions:
                if instr.opcode == IROpcode.LABEL and instr.label:
                    cfg.label_to_block[instr.label] = block

        # Step 2: Establish edges
        num_blocks = len(blocks)
        for i, block in enumerate(blocks):
            last_instr = block.last_instruction()
            next_block = blocks[i + 1] if i + 1 < num_blocks else None

            if last_instr is None:
                if next_block:
                    cls._add_edge(cfg, block, next_block, "fall_through")
                continue

            op = last_instr.opcode

            # Case 1: Unconditional Jump (GOTO)
            if op == IROpcode.JUMP:
                target_label = last_instr.label
                if target_label in cfg.label_to_block:
                    target_block = cfg.label_to_block[target_label]
                    cls._add_edge(cfg, block, target_block, "jump", condition_value="goto")
                else:
                    cfg.unresolved_targets.append(str(target_label))
                    if validate_targets:
                        raise ValueError(f"Control flow jump targets undefined label: '{target_label}'")

            # Case 2: Conditional Jump (IF_FALSE / IF_TRUE)
            elif op == IROpcode.CONDITIONAL_JUMP:
                target_label = last_instr.label
                branch_type = last_instr.operator or "IF_FALSE"

                # Branch Taken Edge
                if target_label in cfg.label_to_block:
                    target_block = cfg.label_to_block[target_label]
                    cls._add_edge(
                        cfg,
                        block,
                        target_block,
                        "branch_taken",
                        condition_value="false" if branch_type == "IF_FALSE" else "true",
                    )
                else:
                    cfg.unresolved_targets.append(str(target_label))
                    if validate_targets:
                        raise ValueError(f"Conditional branch targets undefined label: '{target_label}'")

                # Fall-through Edge (Branch Not Taken)
                if next_block:
                    cls._add_edge(
                        cfg,
                        block,
                        next_block,
                        "branch_not_taken",
                        condition_value="true" if branch_type == "IF_FALSE" else "false",
                    )

            # Case 3: Return
            elif op == IROpcode.RETURN:
                # Execution returns from function; does not fall through
                pass

            # Case 4: Function End
            elif op == IROpcode.FUNCTION_END:
                # Function exit boundary; does not fall through to adjacent function
                pass

            # Case 5: Normal sequential statement
            else:
                if next_block:
                    # Do not fall through into a different function header
                    first_of_next = next_block.first_instruction()
                    if first_of_next and first_of_next.opcode == IROpcode.FUNCTION_BEGIN:
                        pass
                    else:
                        cls._add_edge(cfg, block, next_block, "fall_through")

        # Step 3: Identify exit blocks (blocks with no successors, or ending in RETURN)
        for block in blocks:
            last = block.last_instruction()
            if not block.successors or (last and last.opcode in (IROpcode.RETURN, IROpcode.FUNCTION_END)):
                cfg.exit_blocks.append(block.name)

        return cfg

    @classmethod
    def _add_edge(
        cls,
        cfg: ControlFlowGraph,
        source: BasicBlock,
        target: BasicBlock,
        edge_type: str,
        condition_value: Optional[str] = None,
    ) -> None:
        """Add a directed edge and link predecessor/successor sets."""
        source.successors.add(target.block_id)
        target.predecessors.add(source.block_id)
        cfg.edges.append(
            CFGEdge(
                from_block=source.name,
                to_block=target.name,
                edge_type=edge_type,
                condition_value=condition_value,
            )
        )
