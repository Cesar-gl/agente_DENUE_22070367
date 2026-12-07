import json
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from app.herramientas import (
    cargar_datos,
    buscar_actividades,
    contar,
    ranking,
    listar,
)

load_dotenv()

INSTRUCCIONES_SISTEMA = """
Eres un analista de datos del DENUE (INEGI 05/2026) para Tampico y Ciudad Madero.
Reglas estrictas:
1. Todo conteo, ranking, listado o búsqueda de actividades DEBE venir del resultado de las herramientas. Nunca inventes números, totales ni nombres de negocios.
2. Si una consulta no devuelve resultados o falta precisión, dilo con claridad y sugiere cómo acotarla.
3. Responde en español, de forma clara y concisa, citando únicamente los datos devueltos por las herramientas.
""".strip()


class AgenteDENUE:
    def __init__(
        self,
        ruta_denue: str = "data/denue_tampico_madero.csv",
        ruta_sectores: str = "data/sectores_scian.csv",
    ) -> None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("Falta GEMINI_API_KEY en el archivo .env")

        self.modelo = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.client = genai.Client(api_key=api_key)
        self.df, self.sectores = cargar_datos(ruta_denue, ruta_sectores)

        # Envolvemos las funciones para que el modelo no tenga que pasar df/sectores a mano
        def tool_buscar_actividades(termino: str, limite: int = 20) -> str:
            """Busca actividades económicas y códigos SCIAN que coincidan con un término."""
            res = buscar_actividades(self.df, termino=termino, sectores=self.sectores, limite=limite)
            return json.dumps(res, ensure_ascii=False)

        def tool_contar(
            municipio: str | None = None,
            colonia: str | None = None,
            actividad: str | None = None,
            codigo_act: str | None = None,
            sector: str | None = None,
            estrato: str | None = None,
        ) -> str:
            """Cuenta establecimientos según los filtros indicados."""
            total = contar(
                self.df,
                municipio=municipio,
                colonia=colonia,
                actividad=actividad,
                codigo_act=codigo_act,
                sector=sector,
                estrato=estrato,
            )
            return json.dumps({"total": total}, ensure_ascii=False)

        def tool_ranking(
            por: str = "colonia",
            top_n: int = 10,
            municipio: str | None = None,
            colonia: str | None = None,
            actividad: str | None = None,
            codigo_act: str | None = None,
            sector: str | None = None,
            estrato: str | None = None,
        ) -> str:
            """Genera un ranking ordenado de mayor a menor por colonia, actividad, codigo_act, sector o estrato."""
            res = ranking(
                self.df,
                por=por,
                top_n=top_n,
                municipio=municipio,
                colonia=colonia,
                actividad=actividad,
                codigo_act=codigo_act,
                sector=sector,
                estrato=estrato,
                sectores=self.sectores,
            )
            return json.dumps(res, ensure_ascii=False)

        def tool_listar(
            limite: int = 10,
            municipio: str | None = None,
            colonia: str | None = None,
            actividad: str | None = None,
            codigo_act: str | None = None,
            sector: str | None = None,
            estrato: str | None = None,
        ) -> str:
            """Lista establecimientos que cumplen los filtros indicados hasta un límite."""
            res = listar(
                self.df,
                limite=limite,
                municipio=municipio,
                colonia=colonia,
                actividad=actividad,
                codigo_act=codigo_act,
                sector=sector,
                estrato=estrato,
            )
            return json.dumps(res, ensure_ascii=False)

        self.config = types.GenerateContentConfig(
            system_instruction=INSTRUCCIONES_SISTEMA,
            tools=[tool_buscar_actividades, tool_contar, tool_ranking, tool_listar],
            temperature=0.0,
        )

    def preguntar(self, mensaje: str) -> str:
        respuesta = self.client.models.generate_content(
            model=self.modelo,
            contents=mensaje,
            config=self.config,
        )
        return respuesta.text or ""