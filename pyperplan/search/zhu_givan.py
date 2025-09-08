from collections import deque
import logging

# Assuming the Node, Edge, and Task classes are defined as you provided.
from . import searchspace
from ..task import Task, Operator

# ... (Your Node and Edge classes remain the same) ...
class Node:
    def __init__(self, object: any, label: str):
        self.object = object
        self.label = label
    
    def __str__(self):
        # Make the string representation more compact and readable for debugging
        obj_str = self.object if isinstance(self.object, str) else self.object.name
        return f"<{self.label.upper()}: {obj_str}>"

    # Add hash and eq to make Node objects hashable for sets and dict keys
    def __hash__(self):
        return hash((self.label, str(self.object)))

    def __eq__(self, other):
        return isinstance(other, Node) and self.label == other.label and str(self.object) == str(other.object)

class Edge:
    def __init__(self, from_node: Node, to_node: Node):
        self.from_node = from_node
        self.to_node = to_node

    def __eq__(self, other):
        return self.from_node == other.from_node and self.to_node == other.to_node

    def __hash__(self):
        return hash((self.from_node, self.to_node))

    def __repr__(self):
        return self.__str__()
    
    def __str__(self):
        return f"<Edge {self.from_node} -> {self.to_node}>"


def get_successors(node : Node, edges : set[Edge]) -> set[Node]:
    """Helper function to get all direct successors of a node."""
    successors = set()
    for edge in edges:
        if edge.from_node == node:
            successors.add(edge.to_node)
    return successors

def zhu_givan(planning_task: Task):
    """
    Extracts landmarks from a planning task using the Zhu-Givan method
    based on a simplified Relaxed Task Graph (sRTG).
    """
    nodes: set[Node] = set()
    map_operator_to_and_node: dict[Operator, Node] = {}
    map_fact_to_or_node: dict[str, Node] = {}

    # 1. Create nodes for all facts (OR) and operators (AND)
    for fact in planning_task.facts:
        node = Node(object=fact, label="or")
        nodes.add(node)
        map_fact_to_or_node[fact] = node
        
    for operator in planning_task.operators:
        node = Node(object=operator, label="and")
        nodes.add(node)
        map_operator_to_and_node[operator] = node

    # 2. Create special initial and goal nodes
    initial_node = Node(object="<initial state>", label="and")
    nodes.add(initial_node)
    goal_node = Node(object="<goal>", label="and")
    nodes.add(goal_node)

    # 3. Construct the graph edges with CORRECTED directions
    edges: set[Edge] = set()
    
    # For each operator, create edges from it to its preconditions
    # and from its add-effects TO the operator itself.
    for operator, and_node in map_operator_to_and_node.items():
        # Edge: operator -> precondition  (o -> p)
        for pre in operator.preconditions:
            or_node_pre = map_fact_to_or_node.get(pre)
            if or_node_pre:
                edges.add(Edge(from_node=and_node, to_node=or_node_pre))
                
        # CORRECTED Edge: add_effect -> operator  (a -> o)
        for add in operator.add_effects:
            or_node_add = map_fact_to_or_node.get(add)
            if or_node_add:
                edges.add(Edge(from_node=or_node_add, to_node=and_node))

    # CORRECTED Edge: initial_fact -> initial_node (v -> I)
    for init_fact in planning_task.initial_state:
        or_node_init = map_fact_to_or_node.get(init_fact)
        if or_node_init:
            edges.add(Edge(from_node=or_node_init, to_node=initial_node))
    
    # Edge: goal_node -> goal_fact (G -> v)
    for goal_fact in planning_task.goals:
        or_node_goal = map_fact_to_or_node.get(goal_fact)
        if or_node_goal:
            edges.add(Edge(from_node=goal_node, to_node=or_node_goal))

    # 4. Pre-calculate successors for efficiency
    successors = {node: get_successors(node, edges) for node in nodes}

    # 5. Initialize landmark sets
    landmarks = {node: nodes.copy() for node in nodes}

    # 6. Iteratively apply update rules until a fixpoint is reached
    while True:
        changed = False
        for node in nodes:
            old_landmarks = landmarks[node]
            
            node_successors = successors[node]
            new_landmarks = set()

            if not node_successors:
                # If a node has no successors (e.g., a fact from the initial state),
                # its only landmark is itself.
                new_landmarks = {node}
            elif node.label == "or":
                # OR node: {n} U (Intersection of successor landmarks)
                # Note: Start intersection with a copy of all nodes
                intersected_lms = nodes.copy()
                for succ in node_successors:
                    intersected_lms.intersection_update(landmarks[succ])
                new_landmarks = {node}.union(intersected_lms)
            elif node.label == "and":
                # AND node: {n} U (Union of successor landmarks)
                unioned_lms = set()
                for succ in node_successors:
                    unioned_lms.update(landmarks[succ])
                new_landmarks = {node}.union(unioned_lms)
            
            if new_landmarks != old_landmarks:
                landmarks[node] = new_landmarks
                changed = True
        
        if not changed:
            break
            
    # 7. Return the landmarks for the goal node.
    # You can now use these landmarks in your heuristic.
    goal_landmarks = landmarks[goal_node]
    
    print("<landmarks-set>")
    for lm in goal_landmarks:
        if lm.label == "and" and isinstance(lm.object, Operator):
            print(f"{lm.object.name}")
    print("</landmarks-set>")
    print("<landmark-ordering-constraints>")
    for lm in goal_landmarks:
        if lm.label == "and" and isinstance(lm.object, Operator):
            first = True
            requirements = []
            for dep in landmarks[lm]:
                if dep in goal_landmarks and dep.label == "and" and isinstance(dep.object, Operator):
                    if dep != lm:
                        requirements.append(dep.object.name)
            if requirements:
                print(f"{lm.object.name}: {{{', '.join(requirements)}}}")
    print("</landmark-ordering-constraints>")
    return None