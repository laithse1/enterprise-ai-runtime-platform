from app.models.response_models import Usage


class UsageService:
    def estimate_tokens(self, text: str) -> Usage:
        token_estimate = max(1, len(text.split()))
        return Usage(input_tokens=token_estimate, output_tokens=0, total_tokens=token_estimate)
