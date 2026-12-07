import unicodedata
import pandas as pd


def normalizar(texto: str) -> str:
    if texto is None:
        return ""
    sin_acentos = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")
    return " ".join(sin_acentos.lower().split())


def cargar_datos(ruta_denue: str, ruta_sectores: str) -> tuple[pd.DataFrame, dict[str, str]]:
    df = pd.read_csv(ruta_denue, dtype=str, keep_default_na=False)
    df_sectores = pd.read_csv(ruta_sectores, dtype=str, keep_default_na=False)

    df["colonia_norm"] = df["colonia"].map(normalizar)
    df["actividad_norm"] = df["actividad"].map(normalizar)

    columnas = list(df_sectores.columns)
    clave_col = "sector" if "sector" in columnas else columnas[0]
    valor_col = "nombre" if "nombre" in columnas else columnas[1]
    sectores = dict(zip(df_sectores[clave_col], df_sectores[valor_col]))

    return df, sectores

def _filtrar_df(
    df: pd.DataFrame,
    municipio: str | None = None,
    colonia: str | None = None,
    actividad: str | None = None,
    codigo_act: str | None = None,
    sector: str | None = None,
    estrato: str | None = None,
) -> pd.DataFrame:
    res = df
    if municipio:
        res = res[res["municipio"] == municipio]
    if colonia:
        col_norm = normalizar(colonia)
        res = res[res["colonia_norm"].str.contains(col_norm, regex=False)]
    if actividad:
        act_norm = normalizar(actividad)
        res = res[res["actividad_norm"].str.contains(act_norm, regex=False)]
    if codigo_act:
        res = res[res["codigo_act"] == str(codigo_act).strip()]
    if sector:
        res = res[res["sector"] == str(sector).strip()]
    if estrato:
        res = res[res["estrato"] == estrato]
    return res


def buscar_actividades(
    df: pd.DataFrame,
    termino: str,
    sectores: dict[str, str] | None = None,
    limite: int = 20,
) -> list[dict]:
    q = normalizar(termino)
    if not q:
        return []
    mask = df["actividad_norm"].str.contains(q, regex=False)
    if sectores:
        sec_coincidentes = {
            cod for cod, nom in sectores.items()
            if q in normalizar(nom) or q == normalizar(cod)
        }
        if sec_coincidentes:
            mask = mask | df["sector"].isin(sec_coincidentes)

    sub = df[mask]
    if sub.empty:
        return []

    agrupado = (
        sub.groupby(["codigo_act", "actividad"], as_index=False)
        .size()
        .rename(columns={"size": "total"})
        .sort_values(by=["total", "codigo_act"], ascending=[False, True])
        .head(limite)
    )
    return agrupado.to_dict(orient="records")


def contar(
    df: pd.DataFrame,
    municipio: str | None = None,
    colonia: str | None = None,
    actividad: str | None = None,
    codigo_act: str | None = None,
    sector: str | None = None,
    estrato: str | None = None,
) -> int:
    return int(
        len(
            _filtrar_df(
                df,
                municipio=municipio,
                colonia=colonia,
                actividad=actividad,
                codigo_act=codigo_act,
                sector=sector,
                estrato=estrato,
            )
        )
    )


def ranking(
    df: pd.DataFrame,
    por: str = "colonia",
    top_n: int = 10,
    municipio: str | None = None,
    colonia: str | None = None,
    actividad: str | None = None,
    codigo_act: str | None = None,
    sector: str | None = None,
    estrato: str | None = None,
    sectores: dict[str, str] | None = None,
) -> list[dict]:
    sub = _filtrar_df(
        df,
        municipio=municipio,
        colonia=colonia,
        actividad=actividad,
        codigo_act=codigo_act,
        sector=sector,
        estrato=estrato,
    )
    if sub.empty or por not in sub.columns:
        return []

    agrupado = (
        sub.groupby(por, as_index=False)
        .size()
        .rename(columns={"size": "total"})
        .sort_values(by=["total", por], ascending=[False, True])
        .head(top_n)
    )
    filas = agrupado.to_dict(orient="records")
    if por == "sector" and sectores:
        for fila in filas:
            fila["nombre_sector"] = sectores.get(fila["sector"], "")
    return filas


def listar(
    df: pd.DataFrame,
    limite: int = 10,
    municipio: str | None = None,
    colonia: str | None = None,
    actividad: str | None = None,
    codigo_act: str | None = None,
    sector: str | None = None,
    estrato: str | None = None,
) -> list[dict]:
    sub = _filtrar_df(
        df,
        municipio=municipio,
        colonia=colonia,
        actividad=actividad,
        codigo_act=codigo_act,
        sector=sector,
        estrato=estrato,
    ).head(limite)
    cols = [c for c in ["id", "nombre", "actividad", "colonia", "municipio", "estrato"] if c in sub.columns]
    return sub[cols].to_dict(orient="records")