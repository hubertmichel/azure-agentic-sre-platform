"""Illustrative policy evaluator, not production authorization."""

READ_ONLY = frozenset({"query_logs", "query_metrics", "inspect_deployment"})
CONTROLLED = frozenset({"restart_workload", "rollback_deployment", "scale_workload"})


def evaluate(action: str, environment: str, in_scope: bool = False,
             approval_verified: bool = False) -> str:
    """Inputs must originate from a trusted enforcement service in a real system."""
    if environment not in {"staging", "production"} or in_scope is not True:
        return "DENIED"
    if action in READ_ONLY:
        return "ALLOWED"
    if action in CONTROLLED:
        if environment == "production" and approval_verified is not True:
            return "APPROVAL_REQUIRED"
        return "ALLOWED"
    return "DENIED"
