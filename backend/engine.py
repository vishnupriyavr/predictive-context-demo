import networkx as nx
import redis
import json

class PredictiveContextEngine:
    def __init__(self):
        # Connect to high-speed buffer
        self.cache = redis.Redis(host='localhost', port=6379, db=0)
        self.graph = nx.DiGraph()
        self._initialize_probabilistic_map()

    def _initialize_probabilistic_map(self):
        """
        Build a graph where edges represent transition probabilities.
        In a real app, these weights would be learned from user logs.
        """
        # Node: (Entity, Context_Payload)
        nodes = {
            "auth_error": "User is having login issues. Reference: OAuth2 Docs, Reset Flow.",
            "billing_inquiry": "User asking about invoices. Reference: Stripe API, Refund Policy.",
            "refund_policy": "Refunds allowed within 30 days. Requires: Manager Approval.",
            "mfa_setup": "Multi-factor auth setup. Reference: Google Authenticator guide."
        }
        
        for node, context in nodes.items():
            self.graph.add_node(node, context=context)

        # Add edges with weights (probabilities)
        self.graph.add_edge("auth_error", "mfa_setup", weight=0.85)
        self.graph.add_edge("billing_inquiry", "refund_policy", weight=0.92)

    def shadow_walk(self, current_state: str, session_id: str):
        logs = []
        if not self.graph.has_node(current_state):
            return ["State not found in graph."]

        neighbors = self.graph[current_state]
        predictions = sorted(neighbors.items(), key=lambda x: x[1]['weight'], reverse=True)

        for next_node, data in predictions:
            context_payload = self.graph.nodes[next_node]['context']
            cache_key = f"predictive:{session_id}:next"
            
            self.cache.setex(
                cache_key, 
                60, 
                json.dumps({"node": next_node, "context": context_payload, "prob": data['weight']})
            )
            msg = f"✅ Pre-loaded: {next_node} (Prob: {data['weight']*100}%)"
            logs.append(msg)
        
        return logs
    
    def get_instant_context(self, session_id: str):
        """Retrieve pre-fetched context in <2ms"""
        cached = self.cache.get(f"predictive:{session_id}:next")
        return json.loads(cached) if cached else None