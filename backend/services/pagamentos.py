from services.store import ApiError


PAYMENT_METHODS = {"pix", "card", "cash"}


def simulate_payment(method, total_cents, result="approved"):
    if not isinstance(method, str) or method not in PAYMENT_METHODS:
        raise ApiError(400, "invalid_payment_method", "Escolha Pix, cartão ou dinheiro.")
    if isinstance(total_cents, bool) or not isinstance(total_cents, int) or total_cents < 0:
        raise ApiError(400, "invalid_total", "O valor do pedido é inválido.")
    if not isinstance(result, str) or result not in {"approved", "refused"}:
        raise ApiError(400, "invalid_payment_result", "O resultado simulado deve ser approved ou refused.")
    return {
        "method": method,
        "status": result,
        "amount_cents": total_cents,
        "charged": False,
        "message": (
            "Pagamento aprovado na simulação. Nenhum valor foi cobrado."
            if result == "approved"
            else "Pagamento recusado na simulação. Nenhum valor foi cobrado."
        ),
    }
