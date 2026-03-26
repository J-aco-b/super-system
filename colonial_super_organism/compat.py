from __future__ import annotations

from typing import Any, Callable, Dict

try:
    from langchain_core.runnables import RunnableLambda, RunnableParallel

    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

    class RunnableLambda:
        def __init__(self, func: Callable[[Any], Any]):
            self.func = func

        def invoke(self, input_value: Any) -> Any:
            return self.func(input_value)

        def __or__(self, other: "RunnableLambda") -> "RunnableLambda":
            return RunnableLambda(lambda input_value: other.invoke(self.invoke(input_value)))

    class RunnableParallel:
        def __init__(self, steps: Dict[str, Callable[[Any], Any]]):
            self.steps = steps

        def invoke(self, input_value: Any) -> Dict[str, Any]:
            results: Dict[str, Any] = {}
            for name, step in self.steps.items():
                if hasattr(step, "invoke"):
                    results[name] = step.invoke(input_value)
                else:
                    results[name] = step(input_value)
            return results
