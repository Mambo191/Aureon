# llm_interpreter.py
"""
LLM integration for interpreting productivity metrics.
LLM only receives computed metrics, never raw data or databases.
"""
import json
from typing import Dict, Any, Optional
import os


class LLMInterpreter:
    """Interprets computed metrics using LLM (optional)"""

    def __init__(self, llm_enabled: bool = False, llm_api_key: Optional[str] = None):
        """
        Initialize LLM interpreter with feature flag.

        Args:
            llm_enabled: Feature flag to enable/disable LLM
            llm_api_key: API key for LLM service (optional)
        """
        self.llm_enabled = llm_enabled and llm_api_key is not None
        self.llm_api_key = llm_api_key

        # Fallback rule-based interpreter (always works)
        self.rule_interpreter = RuleBasedInterpreter()

    def interpret_metrics(self, metrics: Dict[str, Any], context: Optional[Dict] = None) -> str:
        """
        Interpret computed metrics using LLM (if enabled) or rules.

        Args:
            metrics: Already computed metrics (e.g., typing_intensity, friction_score)
            context: Optional context (e.g., time_of_day, day_of_week)

        Returns:
            str: Natural language interpretation
        """
        # Ensure LLM never gets raw data
        safe_metrics = self._sanitize_metrics(metrics)

        if self.llm_enabled and self.llm_api_key:
            try:
                return self._llm_interpret(safe_metrics, context)
            except Exception as e:
                print(f"LLM interpretation failed: {e}")
                # Fall back to rule-based
                return self.rule_interpreter.interpret(safe_metrics, context)

        # Always fall back to rule-based if LLM disabled or fails
        return self.rule_interpreter.interpret(safe_metrics, context)

    def _sanitize_metrics(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Ensure only computed metrics are passed to LLM.
        Removes any raw data or database connections.
        """
        # Whitelist of safe metric names
        safe_keys = {
            'typing_intensity', 'friction_score', 'focus_stability',
            'baseline_level', 'detected_state', 'confidence',
            'percent_changes', 'significant_changes', 'current_metrics'
        }

        safe_metrics = {}
        for key, value in metrics.items():
            if key in safe_keys:
                # Ensure no database objects or raw data
                if not self._is_unsafe_value(value):
                    safe_metrics[key] = value

        return safe_metrics

    def _is_unsafe_value(self, value: Any) -> bool:
        """Check if value contains unsafe data types."""
        unsafe_types = (bytes, memoryview, type, object)

        if isinstance(value, unsafe_types):
            return True

        # Check for SQL/database-like objects
        if hasattr(value, 'execute') or hasattr(value, 'fetch'):
            return True

        return False

    def _llm_interpret(self, metrics: Dict[str, Any], context: Optional[Dict]) -> str:
        """
        Send metrics to LLM for interpretation.
        This is a template - implement with actual LLM API.
        """
        # Build safe prompt with only computed metrics
        prompt = self._build_llm_prompt(metrics, context)

        # Example: Using OpenAI (you'd implement your chosen LLM)
        # import openai
        # openai.api_key = self.llm_api_key
        # response = openai.ChatCompletion.create(...)
        # return response.choices[0].message.content

        # For now, return placeholder
        return f"LLM interpretation would analyze: {json.dumps(metrics, default=str)[:100]}..."

    def _build_llm_prompt(self, metrics: Dict[str, Any], context: Optional[Dict]) -> str:
        """Build safe prompt with only computed metrics."""
        prompt = f"""
        Analyze these productivity metrics:
        {json.dumps(metrics, indent=2, default=str)}

        Context: {context or 'No additional context'}

        Provide a concise 2-3 sentence interpretation focusing on:
        1. What the metrics suggest about productivity
        2. Any notable patterns or changes
        3. Brief, actionable insight

        Do NOT compute metrics, access databases, or invent data.
        Only interpret what's provided.
        """
        return prompt


class RuleBasedInterpreter:
    """Fallback rule-based interpreter (always works)"""

    def interpret(self, metrics: Dict[str, Any], context: Optional[Dict] = None) -> str:
        """Rule-based interpretation of metrics."""
        insights = []

        # Example rule-based logic
        typing_intensity = metrics.get('typing_intensity')
        friction_score = metrics.get('friction_score')
        focus_stability = metrics.get('focus_stability')

        if typing_intensity is not None:
            if typing_intensity > 80:
                insights.append("High typing activity suggests focused work.")
            elif typing_intensity < 20:
                insights.append("Low typing activity may indicate planning or breaks.")

        if friction_score is not None and friction_score > 0.15:
            insights.append("Elevated backspace ratio suggests some distraction or complex editing.")

        if focus_stability is not None:
            if focus_stability < 4:
                insights.append("Stable app usage indicates good focus.")
            elif focus_stability > 8:
                insights.append("Frequent app switching suggests multitasking.")

        # State-based insights
        state = metrics.get('detected_state', {}).get('state', 'normal')
        if state != 'normal':
            insights.append(f"Patterns suggest {state.replace('_', ' ')}.")

        # Baseline context
        baseline = metrics.get('baseline_level', '')
        if baseline.startswith('learning_'):
            level = int(baseline.split('_')[1])
            if level < 3:
                insights.append("Still establishing baseline patterns.")

        return " ".join(insights) if insights else "Patterns within normal range."


# Configuration helper
def get_llm_config():
    """Get LLM configuration from environment or config file."""
    llm_enabled = os.getenv('AUREON_LLM_ENABLED', 'false').lower() == 'true'
    llm_api_key = os.getenv('AUREON_LLM_API_KEY')

    return {
        'llm_enabled': llm_enabled,
        'llm_api_key': llm_api_key
    }


# Usage example
def create_interpreter() -> LLMInterpreter:
    """Factory function to create interpreter with feature flag."""
    config = get_llm_config()
    return LLMInterpreter(
        llm_enabled=config['llm_enabled'],
        llm_api_key=config['llm_api_key']
    )


# Integration with existing system
def enhance_insight_with_llm(metrics_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Add LLM interpretation to existing metrics result.

    Args:
        metrics_result: Output from generate_comprehensive_insight()

    Returns:
        Enhanced result with LLM interpretation if enabled
    """
    interpreter = create_interpreter()

    # Extract only computed metrics for LLM
    safe_metrics = {
        'current_metrics': metrics_result.get('current_metrics', {}),
        'baseline_level': metrics_result.get('baseline_level', ''),
        'detected_state': metrics_result.get('detected_state', {}),
        'comparison': metrics_result.get('comparison', {})
    }

    # Get interpretation
    interpretation = interpreter.interpret_metrics(safe_metrics)

    # Add to result
    enhanced = metrics_result.copy()
    enhanced['llm_interpretation'] = interpretation
    enhanced['llm_enabled'] = interpreter.llm_enabled

    return enhanced


# Quick test
if __name__ == "__main__":
    # Test with and without LLM
    test_metrics = {
        'current_metrics': {
            'typing_intensity': 65.2,
            'friction_score': 0.12,
            'focus_stability': 5.3
        },
        'baseline_level': 'learning_3',
        'detected_state': {
            'state': 'normal',
            'confidence': 0.7
        }
    }

    # Test with LLM disabled (default)
    interpreter_disabled = LLMInterpreter(llm_enabled=False)
    print("Rule-based:", interpreter_disabled.interpret_metrics(test_metrics))

    # Test with LLM enabled (but no API key = falls back)
    interpreter_enabled = LLMInterpreter(llm_enabled=True, llm_api_key=None)
    print("LLM (fallback):", interpreter_enabled.interpret_metrics(test_metrics))