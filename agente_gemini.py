"""
Versión Gemini del asistente. Usa las mismas herramientas, instrucciones y funciones de
agente.py; aquí solo cambia cómo se habla con el modelo (SDK google-genai).

Prueba en un notebook:

    from google import genai
    import agente as ag
    import agente_gemini as agg
    bases = ag.preparar_bases(ms, xs, tmec, 2026, 10)
    cliente = genai.Client(api_key="...")
    texto, fuentes, uso = agg.responder(cliente, [], "¿Cómo cerró la balanza en octubre?", bases)
"""

from google.genai import types

import agente as ag
import config as cfg


# =====================================================================
# 1. HERRAMIENTAS EN EL FORMATO DE GEMINI
# =====================================================================

def declaraciones():
    # Las mismas herramientas de agente.py; Gemini las llama "function declarations"
    lista = []
    for h in ag.HERRAMIENTAS:
        lista.append(types.FunctionDeclaration(name=h["name"], description=h["description"],
                                               parameters_json_schema=h["input_schema"]))
    return lista


def configuracion(bases):
    # Instrucciones, herramientas y límites de cada llamada
    config = types.GenerateContentConfig(
        system_instruction=ag.instrucciones(bases),
        tools=[types.Tool(function_declarations=declaraciones())],
        max_output_tokens=cfg.MAX_TOKENS_GEMINI,
        thinking_config=types.ThinkingConfig(thinking_level=cfg.RAZONAMIENTO_GEMINI),
        # Las herramientas las corremos nosotros, para guardar las fuentes
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    return config


# =====================================================================
# 2. CONVERSACIÓN CON EL MODELO
# =====================================================================

def mensaje(rol, texto):
    # Gemini llama "model" al asistente
    if rol == "assistant":
        rol = "model"
    contenido = types.Content(role=rol, parts=[types.Part.from_text(text=texto)])
    return contenido


def sumar_uso(uso, respuesta):
    # Tokens de entrada y de salida (la salida incluye lo que el modelo "piensa")
    meta = respuesta.usage_metadata
    if meta is None:
        return uso
    uso["entrada"] = uso["entrada"] + (meta.prompt_token_count or 0)
    uso["salida"] = uso["salida"] + (meta.candidates_token_count or 0) + (meta.thoughts_token_count or 0)
    return uso


def responder(cliente, historial, pregunta, bases, modelo=cfg.MODELO_GEMINI):
    # Regresa el texto de la respuesta, las herramientas usadas (fuentes) y los tokens gastados
    # 1. Conversación previa (solo texto) y la pregunta nueva
    contenidos = []
    for previo in historial:
        contenidos.append(mensaje(previo["role"], previo["content"]))
    contenidos.append(mensaje("user", pregunta))
    config = configuracion(bases)
    fuentes = []
    uso = {"entrada": 0, "salida": 0}

    # 2. El modelo pide herramientas, aquí se corren y se le regresan, hasta que contesta
    for vuelta in range(cfg.MAX_VUELTAS_IA):
        respuesta = cliente.models.generate_content(model=modelo, contents=contenidos, config=config)
        uso = sumar_uso(uso, respuesta)
        llamadas = respuesta.function_calls
        if not llamadas:
            texto = respuesta.text
            if not texto:
                texto = "El modelo no regresó texto. Intenta de nuevo o reformula la pregunta."
            return texto, fuentes, uso

        # Se guarda la respuesta completa del modelo (Gemini 3 necesita sus "thought signatures")
        contenidos.append(respuesta.candidates[0].content)
        partes = []
        for llamada in llamadas:
            args = dict(llamada.args or {})
            resultado = ag.ejecutar_herramienta(llamada.name, args, bases)
            fuentes.append({"herramienta": llamada.name, "argumentos": args, "resultado": resultado})
            partes.append(types.Part.from_function_response(name=llamada.name, response=resultado,
                                                            id=llamada.id))
        contenidos.append(types.Content(role="user", parts=partes))

    # 3. Si se acabaron las vueltas sin respuesta
    texto = "No pude terminar el cálculo con las herramientas disponibles. Intenta con una pregunta más acotada."
    return texto, fuentes, uso
