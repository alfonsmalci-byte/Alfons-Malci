"""QA manual: comprueba un túnel SSH ya establecido y anclado por el operador.
No crea servidores, no lee claves ni cambia Luna. No sustituye una prueba SSH.
"""
import argparse
import http.client
import json
import sys

MODEL = 'luna-oracle'
MAX_BYTES = 65536


def require(condition, message):
    if not condition:
        raise ValueError(message)


def request(port, method, path, body=None):
    # No DNS, proxies, redirecciones ni endpoints configurables externos.
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=180)
    try:
        c.request(method, path, body=None if body is None else json.dumps(body),
                  headers={'Content-Type': 'application/json', 'Accept': 'application/json'})
        with c.getresponse() as r:
            require(r.status == 200, f'HTTP {r.status} en {path}')
            raw = r.read(MAX_BYTES + 1)
            require(len(raw) <= MAX_BYTES, 'respuesta demasiado grande')
            return json.loads(raw)
    finally:
        c.close()


def check(port, transport=request):
    require(isinstance(port, int) and not isinstance(port, bool) and 1024 <= port <= 65535,
            'puerto local inválido')
    health = transport(port, 'GET', '/health')
    require(isinstance(health, dict) and health.get('status') == 'ok', 'motor no listo')
    models = transport(port, 'GET', '/v1/models')
    require(isinstance(models, dict) and isinstance(models.get('data'), list), 'lista de modelos inválida')
    require(any(isinstance(m, dict) and m.get('id') == MODEL for m in models['data']),
            'modelo esperado no anunciado')
    # Dos pruebas diferentes; jamás enviar contenido del usuario ni hacer fallback.
    for number in (7, 13):
        response = transport(port, 'POST', '/v1/chat/completions', {
            'model': MODEL,
            'messages': [{'role': 'user', 'content': f'Responde únicamente con el número {number}.'}],
            'max_tokens': 16, 'temperature': 0, 'stream': False,
        })
        require(isinstance(response, dict) and response.get('model') == MODEL, 'modelo de respuesta incorrecto')
        choices = response.get('choices')
        require(isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict), 'choices inválido')
        choice = choices[0]
        message = choice.get('message')
        require(choice.get('finish_reason') == 'stop' and isinstance(message, dict) and
                message.get('role') == 'assistant', 'respuesta no finalizada')
        answer = message.get('content')
        require(isinstance(answer, str) and answer.strip() in (str(number), f'{number}.'),
                'respuesta de inferencia no coincide')
    return 'QA_ENDPOINT_LOCAL_OK; identidad SSH, RAM remota e integración Luna requieren evidencia separada'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', type=int, default=18089)
    args = p.parse_args()
    try:
        print(check(args.port))
    except (ValueError, OSError, http.client.HTTPException) as e:
        print(f'QA_ENDPOINT_NO_CONFIRMADO: {type(e).__name__}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
