
class DepthController:
    def __init__(self, max_depth: int = 3):
        self.max_depth = max_depth

    def determine_next_step(self, current_depth: int, similarity_score: float) -> str:
        """
        Decides whether to dive deeper, stay, or move on.
        Returns: 'deepen', 'next_topic', 'repeat'
        """
        # Stop after max_depth questions (User requested 3)
        if current_depth >= self.max_depth:
            return "next_topic"
        
        # Deep dive ONLY if similarity score is less (e.g., < 0.75)
        # If score is high (good answer), we move to next topic.
        if similarity_score < 0.75:
            return "deepen"
        
        # If score is good, move on
        return "next_topic"
