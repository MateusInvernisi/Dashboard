import altair as alt

PT_NUMBER = {
    "decimal": ",", "thousands": ".", "grouping": [3],
    "currency": ["R$", ""], "percent": "%"
}
PT_TIME = {
    "dateTime": "%A, %e de %B de %Y %X",
    "date": "%d/%m/%Y",
    "time": "%H:%M:%S",
    "periods": ["AM", "PM"],
    "days": [
        "domingo","segunda-feira","terça-feira","quarta-feira",
        "quinta-feira","sexta-feira","sábado"
    ],
    "shortDays": ["dom","seg","ter","qua","qui","sex","sáb"],
    "months": [
        "janeiro","fevereiro","março","abril","maio","junho",
        "julho","agosto","setembro","outubro","novembro","dezembro"
    ],
    "shortMonths": ["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"],
}

def enable_pt_locale():
    """
    Habilita locale pt-BR em Altair/Vega, usando UTC no eixo temporal quando possível.
    Tolerante a versões (não quebra se o tema não existir).
    """
   
    alt.renderers.set_embed_options(formatLocale=PT_NUMBER, timeFormatLocale=PT_TIME)

    try:
        alt.themes.register(
            "pt_BR_utc",
            lambda: {
                "config": {
                    "locale": {"number": PT_NUMBER, "time": PT_TIME},
                    "time": {"useUTC": True},
                }
            },
        )
        alt.themes.enable("pt_BR_utc")
    except Exception:
        pass
