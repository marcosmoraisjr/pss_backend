def format_validation_errors(raw_errors: dict):
    """
    Converte erros de validação para formato amigável.
    """
    formatted = []

    for field, errors in raw_errors.items():
        for err in errors:
            msg = str(err)

            if "não pode estar em branco" in msg:
                formatted.append(f"{field} é obrigatório")
            elif "required" in msg.lower():
                formatted.append(f"{field} é obrigatório")
            else:
                formatted.append(f"{field}: {msg}")

    return formatted
