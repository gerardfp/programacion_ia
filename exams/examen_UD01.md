## Pregunta

Ollama devuelve HTTP 200. Al ejecutar la primera línea, la variable `contenido` recibe el texto «Aquí tienes la ficha», seguido de un objeto JSON bien formado.

```python
contenido = respuesta.json()["message"]["content"]
ficha = ContactoCliente.model_validate_json(contenido)
```

¿En qué línea esperarías el fallo? Reconstruye qué dato recibe cada línea y explica cómo puede haberse leído la respuesta HTTP aunque la aplicación todavía carezca de una ficha válida.


## Pregunta

Una clienta escribe «El teclado que compré ayer ha dejado de funcionar. Necesito ayuda para repararlo». La aplicación pide a Ollama que clasifique el mensaje. Compara estos dos contratos de Pydantic.

**Versión A**

```python
from pydantic import BaseModel, Field, field_validator

class SolicitudA(BaseModel):
    intencion: str = Field(description="Clasifica la petición como consulta, compra o soporte.")

    @field_validator("intencion")
    @classmethod
    def comprobar_intencion(cls, valor: str) -> str:
        if valor not in {"consulta", "compra", "soporte"}:
            raise ValueError("Intención fuera del catálogo")
        return valor
```

**Versión B**

```python
from typing import Literal
from pydantic import BaseModel, Field

class SolicitudB(BaseModel):
    intencion: Literal["consulta", "compra", "soporte"] = Field(
        description="Clasifica la petición como consulta, compra o soporte."
    )
```

En cada versión, la aplicación envía el esquema de la clase a Ollama mediante `format`. Ollama aplica ese esquema durante la generación. Después, la aplicación valida la respuesta con `model_validate_json` de la misma clase. Supón que la comunicación funciona. Responde con tus propias palabras.

1. ¿En qué versiones podría Ollama generar el valor «soporte» para el campo `intencion`? Justifica tu respuesta.
2. Si Ollama devuelve `{"intencion": "soporte"}`, ¿aceptarían ambos contratos esa respuesta? Justifica tu respuesta indicando qué parte del código de cada versión determina si el valor es válido o no.
3. Explica por qué ninguna de las dos versiones garantiza que la etiqueta elegida por Ollama refleje lo que pide la clienta. Ilustra tu explicación con una etiqueta que ambos contratos aceptarían y que sería incorrecta en este caso.



## Pregunta

Una aplicación de soporte utiliza el mismo modelo de Ollama para dos tareas. En la primera, recibe una incidencia y genera un título breve para archivarla. En la segunda, ayuda a una técnica a resolver la incidencia. El asistente le propone dos soluciones y ella responde «Ya he probado la primera. Explícame la segunda».

¿Qué endpoint elegirías para cada tarea y por qué? Explica el propósito de `/api/generate` y `/api/chat` a partir de cómo se organiza la entrada de cada uno. En el segundo caso, indica qué mensajes debería enviar la aplicación a Ollama y qué información perdería el modelo si recibiera únicamente la última frase de la técnica.


## Pregunta

En cada vuelta de un bucle, la variable comando contiene el texto que acaba de generar el modelo. La aplicación decide si debe continuar mediante esta condición:

```python
if "TAREA_COMPLETADA" in comando:
    break
```

Reflexiona y valora esta estrategia.

## Pregunta

Observa la petición

```json
{
  "model": "qwen2.5:0.5b",
  "messages": [
    {
      "role": "system",
      "content": "Si el mensaje del usuario contiene la palabra exacta «compra», clasifica la solicitud como compra. En cualquier otro caso, clasifícala como soporte."
    },
    {
      "role": "user",
      "content": "Hice una compra de un teclado y ha dejado de funcionar."
    }
  ],
  "format": {
    "type": "object",
    "properties": {
      "intencion": { "type": "string", "enum": ["consulta", "soporte"] }
    },
    "required": ["intencion"]
  },
  "stream": false
}
```

Predice qué respuesta esperarías. Razona tu predicción a partir de lo que observas y explica qué otros valores podría devolver el modelo con esta configuración.

Explica qué cambios harías en la configuración para esperar respuestas diferentes.


## Pregunta

Una aplicación utiliza Ollama para extraer de un mensaje el nombre de un cliente y el número de unidades que desea reservar. El servicio admite entre 1 y 20 unidades por reserva. Al procesar una solicitud, el modelo devuelve {"nombre": "Ana", "unidades": 0}.

Enumera, en el orden en que intervienen, las cuatro capas estudiadas en la UD01. Explica en una frase qué aporta cada una y utiliza el caso de Ana para razonar cómo puede una ficha tener los campos y tipos esperados y, aun así, tener que rechazarse.


## Pregunta

La función `extraer_contacto()` se utiliza para dar de alta a un cliente. En un primer intento, se pierde la conexión con Ollama antes de recibir una respuesta. En un segundo intento, Ollama devuelve una ficha, pero falta el campo obligatorio email.

Explica cómo tratarías cada fallo dentro de `extraer_contacto()` y qué recibiría el programa que la llamó. 

## Pregunta

El contrato de una ficha de cliente exige que el correo contenga exactamente una @ y que la parte posterior incluya al menos un punto. Para la intención, admite tres valores: consulta, compra y soporte.

Describe con tus propias palabras, sin escribir código, dos pruebas que aplicarías directamente al contrato:

1. Prueba positiva del correo. Propón una ficha que deba aceptarse. Indica los valores de nombre, email e intencion y explica por qué esperas que pase la validación.

1. Prueba negativa de la intención. Parte de la misma ficha y cambia únicamente la intención para que deba rechazarse. Explica qué comprobarías en el resultado para demostrar que el rechazo se debe precisamente a ese cambio.


## Pregunta

Observa el contrato `ContactoCliente` y el test que se ha preparado para comprobar sus validaciones.

```python
from pydantic import BaseModel, Field, field_validator

class ContactoCliente(BaseModel):
    nombre: str = Field(description="Nombre completo del cliente", min_length=2)
    email: str = Field(description="Dirección de correo electrónico del cliente")
    intencion: str = Field(
        description="Intención principal declarada por el cliente. "
                    "Valores admitidos: consulta, compra, soporte"
    )

    @field_validator("email")
    @classmethod
    def validar_email_didactico(cls, v: str) -> str:
        if v.count("@") != 1:
            raise ValueError("El correo debe contener exactamente un símbolo '@'")

        usuario, dominio = v.split("@")
        if "." not in dominio:
            raise ValueError("El dominio del correo debe contener al menos un punto '.'")

        return v

    @field_validator("intencion")
    @classmethod
    def validar_intencion_cerrada(cls, v: str) -> str:
        valores_admitidos = {"consulta", "compra", "soporte"}
        v_limpio = v.strip().lower()
        if v_limpio not in valores_admitidos:
            raise ValueError(
                f"Intención '{v}' no admitida. Valores permitidos: "
                f"{', '.join(sorted(valores_admitidos))}"
            )
        return v_limpio
```

```python
import pytest
from pydantic import ValidationError

def test_contrato():
    raw_json = '{"nombre": "Lee", "email": "usuario@@correo", "intencion": "reclamo"}'

    with pytest.raises(ValidationError) as exc_info:
        ContactoCliente.model_validate_json(raw_json)
```

El test pasa y una compañera concluye: «Hemos comprobado que funcionan tanto la validación del correo como la de la intención».

Valora esa conclusión. Explica, sin escribir código, **qué le falta comprobar al test** para que su resultado permita sostener la conclusión de la compañera.


## Pregunta

En `tests/test_contratos.py`, cada prueba utiliza una ficha JSON preparada de antemano y la valida con `ContactoCliente.model_validate_json()`. Un compañero propone que, en cada ejecución, sea Ollama quien genere las fichas que se van a validar.

Valora su propuesta. ¿Qué permite comprobar una ficha fija y cómo cambiaría la interpretación de los resultados si las fichas procedieran de llamadas reales al modelo? Para justificar tu respuesta, describe una situación en la que una prueba pudiera pasar en una ejecución y fallar en la siguiente aunque el contrato siguiera siendo el mismo.