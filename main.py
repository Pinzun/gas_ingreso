import pandas as pd
import numpy as np
from pathlib import Path

# Rutas
ROOT_DIR = Path(__file__).parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR  = DATA_DIR / "raw"

# =============================================================================
# 1. CASEN 2024
# =============================================================================

casen = pd.read_stata(RAW_DIR / "casen_2024.dta", convert_categoricals=False)

# Variables módulo H: Registro de Residentes
modulo_h = [
    "tot_per_h", "h1", "edad", "sexo", "pco1_a", "pco1_b", "pco1",
    "h5_cp", "h5_sp", "h5b_1_1", "h5b_1_2", "h5a_2", "h5b_2_1", "h5b_2_2",
    "h5a_3", "h5b_3_1", "h5b_3_2", "h5a_4", "h5b", "ecivil", "h5_10",
    "h5_1a", "h5_1b", "h5_20", "h5_2", "n_nucleos", "nucleo", "pco2_a",
    "pco2_b", "pco2", "h6", "h7a", "h7b", "h7c", "h7d", "h7e", "h7f",
    "informante",
]

# Variables módulo V: Vivienda
modulo_v = [
    "v1", "v2", "v3", "v4", "v5", "v6", "v7", "v9", "v10",
    "v11_o1", "v11_o2", "v12", "v12mt", "v13", "v13_propia", "v13_arrendada",
    "v13_cedida", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v20_esp",
    "v20_red", "v21", "v22", "v23", "v23_sistema", "v23_cajon", "v24", "v24b",
    "v25", "v26", "v27a", "v27b", "v28", "v29a", "v29b", "v30", "v32",
    "v34a", "v34b", "v34c", "v35a", "v35b", "v35c", "v35d", "v36a", "v36b",
    "v36c", "v36d", "v36e", "v37a", "v37b", "v37c", "v37d", "v37e", "v37f",
    "v37g", "v38",
]

# Variables módulo Y: Ingresos (agregados)
modulo_y_persona = [
    "ytotcor",       # Ingreso total corregido (persona)
    "yautcor",       # Ingreso autónomo corregido (persona)
    "ytrabajocor",   # Ingreso del trabajo corregido (persona)
]
modulo_y_hogar = [
    "ytoth",         # Ingreso total del hogar
    "ytotcorh",      # Ingreso total corregido del hogar
    "yauth",         # Ingreso autónomo del hogar
    "yautcorh",      # Ingreso autónomo corregido del hogar
    "ytrabajocorh",  # Ingreso del trabajo corregido del hogar
]
modulo_y_percapita = [
    "ypchtotcor",    # Ingreso total per cápita corregido
    "ypchautcor",    # Ingreso autónomo per cápita corregido
    "ypchtrabcor",   # Ingreso del trabajo per cápita corregido
    "ypchmonecor",   # Ingreso monetario per cápita corregido
]
modulo_y = modulo_y_persona + modulo_y_hogar + modulo_y_percapita

cols_hvy = ["folio", "expr"] + modulo_h + modulo_v + modulo_y
casen_hv = casen[cols_hvy].copy()

# --- Resumen CASEN por hogar (una fila por folio) ---
GAS_CODES = {1, 2}  # 1=gas licuado, 2=gas por red

hogar = (
    casen_hv
    .groupby("folio")
    .agg(
        expr                     = ("expr",         "first"),
        ingreso_total_hogar      = ("ytotcorh",     "first"),
        ingreso_autonomo_hogar   = ("yautcorh",     "first"),
        ingreso_trabajo_hogar    = ("ytrabajocorh", "first"),
        ingreso_percapita        = ("ypchtotcor",   "first"),
        ingreso_promedio_persona = ("ytotcor",      "mean"),
        n_personas               = ("tot_per_h",    "first"),
        gasto_electricidad       = ("v24b",         "first"),
        combustible_cocina       = ("v34a",         "first"),
        combustible_calefaccion  = ("v34b",         "first"),
        combustible_agua_caliente= ("v34c",         "first"),
    )
    .reset_index()
)

hogar["usa_gas"] = (
    hogar["combustible_cocina"].isin(GAS_CODES)
    | hogar["combustible_calefaccion"].isin(GAS_CODES)
    | hogar["combustible_agua_caliente"].isin(GAS_CODES)
)

# =============================================================================
# 2. EPF IX 2022 — Gasto en gas por hogar
# =============================================================================

# Códigos CCIF de gas para uso residencial
CCIF_GAS = {
    "04.5.2.01.01",   # Gas natural por cañería - vivienda principal
    "04.5.2.02.01",   # Gas envasado (cilindro/garrafa)
    "04.5.2.01.02",   # Gas natural por cañería - viviendas secundarias
}

# --- 2a. Gasto mensual en gas por hogar (EPF) ---
gastos = pd.read_stata(RAW_DIR / "base-gastos-ix-epf-stata.dta", convert_categoricals=False)

gasto_gas_epf = (
    gastos[gastos["ccif"].isin(CCIF_GAS)]
    .groupby("folio", as_index=False)["gasto"]
    .sum()
    .rename(columns={"gasto": "gasto_gas_epf"})
)

# --- 2b. Ingresos y factor de expansión por hogar (EPF) ---
personas = pd.read_stata(RAW_DIR / "base-personas-ix-epf-stata.dta", convert_categoricals=False)

hogar_epf = (
    personas
    .groupby("folio", as_index=False)
    .agg(
        fe          = ("fe",                  "first"),
        npersonas   = ("npersonas",           "first"),
        ing_hogar   = ("ing_total_hogar_hd",  "first"),  # ingreso total mensual del hogar
        ing_percap  = ("ing_total_hog_hd_pc", "first"),  # ingreso per cápita
    )
)

# Unir gasto en gas (hogares sin gasto registrado → 0)
hogar_epf = hogar_epf.merge(gasto_gas_epf, on="folio", how="left")
hogar_epf["gasto_gas_epf"] = hogar_epf["gasto_gas_epf"].fillna(0)

# Share de gasto en gas sobre ingreso total del hogar (evita el problema de
# inflación entre EPF 2022 y CASEN 2024 al trabajar con proporciones)
hogar_epf["share_gas"] = np.where(
    hogar_epf["ing_hogar"] > 0,
    hogar_epf["gasto_gas_epf"] / hogar_epf["ing_hogar"],
    np.nan,
)

# =============================================================================
# 3. Quintiles de ingreso per cápita
#    Se calculan en CASEN 2024 (más reciente y representativo) con factor de
#    expansión, y los mismos cortes se aplican a la EPF para asignar quintiles.
# =============================================================================

def weighted_quantile_cuts(series, weights, q=5):
    """Devuelve los cortes de q-tiles ponderados."""
    df_tmp = pd.DataFrame({"val": series, "w": weights}).dropna()
    df_tmp = df_tmp.sort_values("val")
    df_tmp["w_cum"] = df_tmp["w"].cumsum() / df_tmp["w"].sum()
    cuts = [df_tmp["val"].iloc[0] - 1]          # límite inferior
    for p in np.linspace(0, 1, q + 1)[1:-1]:    # cortes internos
        idx = (df_tmp["w_cum"] - p).abs().idxmin()
        cuts.append(df_tmp.loc[idx, "val"])
    cuts.append(df_tmp["val"].iloc[-1] + 1)      # límite superior
    return cuts

cuts = weighted_quantile_cuts(
    hogar["ingreso_percapita"],
    hogar["expr"],
    q=5,
)

hogar["quintil"] = pd.cut(
    hogar["ingreso_percapita"],
    bins=cuts,
    labels=[1, 2, 3, 4, 5],
    include_lowest=True,
).astype("Int64")

hogar_epf["quintil"] = pd.cut(
    hogar_epf["ing_percap"],
    bins=cuts,
    labels=[1, 2, 3, 4, 5],
    include_lowest=True,
).astype("Int64")

# =============================================================================
# 4. Tabla de referencia EPF: gasto en gas y share promedio por quintil
#    (ponderado con factor de expansión)
# =============================================================================

def wavg(df, val_col, w_col):
    mask = df[val_col].notna() & df[w_col].notna()
    d = df[mask]
    if d.empty or d[w_col].sum() == 0:
        return np.nan
    return np.average(d[val_col], weights=d[w_col])

ref_epf = (
    hogar_epf.groupby("quintil")
    .apply(lambda g: pd.Series({
        "gasto_gas_epf_prom":  wavg(g, "gasto_gas_epf", "fe"),
        "share_gas_prom":      wavg(g, "share_gas",     "fe"),
        "pct_usa_gas_epf":     (g["gasto_gas_epf"] > 0).mean(),
    }), include_groups=False)
    .reset_index()
)

# Factor de deflación: EPF IX (referencia ~jun-2022) → CASEN 2024 (~nov-2024)
# IPC acumulado jun-2022 → nov-2024 según INE: +14,7%
IPC_FACTOR = 1.147

ref_epf["gasto_gas_2024"] = ref_epf["gasto_gas_epf_prom"] * IPC_FACTOR
ref_epf["porc_gas_sobre_ingreso"] = (ref_epf["share_gas_prom"] * 100).round(2)

# =============================================================================
# 5. DataFrame final: CASEN hogares + estimación de gasto en gas desde EPF
# =============================================================================

resultado = hogar.merge(
    ref_epf[["quintil", "gasto_gas_2024", "share_gas_prom", "pct_usa_gas_epf"]],
    on="quintil",
    how="left",
)

# Estimación de gasto en gas para cada hogar CASEN:
# Se usa el share promedio del quintil × el ingreso real del hogar
resultado["gasto_gas_estimado"] = (
    resultado["share_gas_prom"] * resultado["ingreso_total_hogar"]
)

print("=" * 60)
print("RESULTADO FINAL")
print("=" * 60)
print(f"Hogares CASEN: {len(resultado):,}")
print(f"Columnas:      {resultado.shape[1]}")
print()
print(resultado[[
    "folio", "quintil", "ingreso_total_hogar", "ingreso_percapita",
    "usa_gas", "gasto_gas_estimado", "share_gas_prom", "gasto_gas_2024"
]].head(10).to_string(index=False))

print()
print("── Gasto estimado en gas por quintil ($ CLP 2024) ──")
print(
    resultado.groupby("quintil")[[
        "ingreso_total_hogar", "gasto_gas_estimado", "share_gas_prom"
    ]]
    .mean()
    .assign(share_gas_prom=lambda d: d["share_gas_prom"].map("{:.2%}".format))
    .rename(columns={
        "ingreso_total_hogar": "ingreso_prom",
        "gasto_gas_estimado":  "gasto_gas_prom",
        "share_gas_prom":      "share_gas",
    })
    .to_string()
)

print()
print("── Tabla referencia EPF (base del cálculo) ──")
print(ref_epf.to_string(index=False))

# =============================================================================
# 6. Exportar resultados
# =============================================================================

PROCESSED_DIR = DATA_DIR / "processed"
PROCESSED_DIR.mkdir(exist_ok=True)

resultado.to_csv(PROCESSED_DIR / "hogares_ingreso_gas.csv", index=False)
ref_epf.to_csv(PROCESSED_DIR / "referencia_epf_quintiles.csv", index=False)

print()
print(f"Archivos exportados en {PROCESSED_DIR}/")
print("  · hogares_ingreso_gas.csv      — un hogar por fila (CASEN + estimación gas)")
print("  · referencia_epf_quintiles.csv — tabla EPF por quintil (base del cálculo)")
