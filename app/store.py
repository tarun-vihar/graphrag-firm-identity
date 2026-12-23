from __future__ import annotations

from datetime import date
from uuid import UUID

from .models import DocumentChunk, Firm, Node, Relationship, RelationshipType


class GraphRepository:
    """Graph port. The memory implementation mirrors the operations a Neptune adapter must provide."""

    def __init__(self) -> None:
        self.nodes: dict[UUID, Node] = {}
        self.relationships: dict[UUID, Relationship] = {}

    def upsert_node(self, node: Node) -> Node:
        self.nodes[node.id] = node
        return node

    def add_relationship(self, relationship: Relationship) -> Relationship:
        self.relationships[relationship.id] = relationship
        return relationship

    def get(self, node_id: UUID) -> Node | None:
        return self.nodes.get(node_id)

    def firms(self) -> list[Firm]:
        return [node for node in self.nodes.values() if isinstance(node, Firm)]

    def outgoing(self, source_id: UUID, types: set[RelationshipType] | None = None, as_of: date | None = None) -> list[Relationship]:
        return [
            edge for edge in self.relationships.values()
            if edge.source_id == source_id and (types is None or edge.type in types) and edge.valid_at(as_of)
        ]

    def incoming(self, target_id: UUID, types: set[RelationshipType] | None = None, as_of: date | None = None) -> list[Relationship]:
        return [
            edge for edge in self.relationships.values()
            if edge.target_id == target_id and (types is None or edge.type in types) and edge.valid_at(as_of)
        ]

    def find_firm(self, name_or_id: str) -> Firm | None:
        for firm in self.firms():
            if str(firm.id) == name_or_id or firm.normalized_name == name_or_id.casefold():
                return firm
            if any(value.casefold() == name_or_id.casefold() for value in firm.identifiers.values()):
                return firm
        return None

    def traverse_ownership(self, start: UUID, as_of: date | None, max_hops: int) -> list[list[UUID]]:
        paths: list[list[UUID]] = []
        def visit(current: UUID, path: list[UUID]) -> None:
            if len(path) > max_hops + 1:
                return
            edges = self.outgoing(current, {RelationshipType.SUBSIDIARY_OF, RelationshipType.ACQUIRED_BY}, as_of)
            if not edges:
                paths.append(path)
                return
            for edge in edges:
                if edge.target_id not in path:
                    visit(edge.target_id, [*path, edge.target_id])
        visit(start, [start])
        return paths

    def chunks(self) -> list[DocumentChunk]:
        return [node for node in self.nodes.values() if isinstance(node, DocumentChunk)]
