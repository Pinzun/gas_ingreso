# Análisis de Gasto en Gas e Ingresos del Hogar

Estima el gasto mensual en gas de los hogares chilenos combinando la
**CASEN 2024** (ingresos) con la **IX EPF 2022** (gasto en gas), dado que
CASEN no registra montos de gasto energético.

---

## Fuentes de datos

| Archivo | Encuesta | Año | Uso |
|---|---|---|---|
| `casen_2024.dta` | CASEN — Ministerio de Desarrollo Social | 2024 | Ingresos del hogar |
| `base-gastos-ix-epf-stata.dta` | IX EPF — INE | 2022 | Gasto mensual en gas |
| `base-personas-ix-epf-stata.dta` | IX EPF — INE | 2022 | Ingresos y factor de expansión EPF |

Los datos correspondientes a la carpeta raw se puedn desscargar del siguien enlace:
https://drive.google.com/file/d/1Jf0p5hY0DX9qG7dPL2J3mpb52C0vY3Uo/view?usp=drive_link

si se deben ubicar en la carpeta data/raw
---

## Metodología

### 1. Procesamiento CASEN 2024

Se seleccionan variables de los módulos **H** (Residentes), **V** (Vivienda) e **Y** (Ingresos).
El dataset se agrega a **nivel de hogar** usando `folio` como identificador único.

Variables de ingreso utilizadas (ya calculadas por MDSF):

| Variable | Descripción |
|---|---|
| `ytotcorh` | Ingreso total corregido del hogar (base del análisis) |
| `yautcorh` | Ingreso autónomo corregido del hogar |
| `ytrabajocorh` | Ingreso del trabajo corregido del hogar |
| `ypchtotcor` | Ingreso total per cápita corregido (base para quintiles) |

**Proxy de uso de gas en CASEN:** las variables `v34a` (cocina), `v34b` (calefacción) y
`v34c` (agua caliente) registran el *tipo* de combustible, no el monto gastado.
Se construye `usa_gas = True` cuando el hogar declara usar gas licuado (código 1)
o gas por red (código 2) en al menos uno de esos usos.

### 2. Procesamiento IX EPF 2022

#### Gasto en gas
Se filtran los siguientes códigos CCIF de la base de gastos:

| Código CCIF | Descripción |
|---|---|
| `04.5.2.01.01` | Gas natural por cañería — vivienda principal |
| `04.5.2.02.01` | Gas envasado (cilindro o garrafa) |
| `04.5.2.01.02` | Gas natural por cañería — viviendas secundarias |

El gasto se agrega por `folio` (suma mensual). Hogares sin registro en esos
códigos se asignan con gasto = $0.

#### Ingreso de referencia EPF
Se usa `ing_total_hogar_hd` (ingreso total mensual del hogar, disponible en
`base-personas-ix-epf-stata.dta`).

#### Share de gasto en gas
Para cada hogar EPF se calcula:

```
share_gas = gasto_gas / ing_total_hogar
```

Esta proporción es el indicador central del análisis porque es **dimensionless**
y mitiga el problema de comparar montos nominales entre 2022 y 2024.

### 3. Quintiles de ingreso

Los cortes de quintil se calculan sobre el **ingreso per cápita de CASEN 2024**
(`ypchtotcor`) usando el factor de expansión `expr` como ponderador
(cuantiles ponderados).

Los **mismos cortes monetarios** se aplican a la EPF (`ing_total_hog_hd_pc`)
para asignar a cada hogar EPF su quintil equivalente. Esto permite comparar
en la misma escala de ingresos.

### 4. Tabla de referencia EPF por quintil

Para cada quintil se calculan (ponderado por `fe`):

| Campo | Descripción |
|---|---|
| `gasto_gas_epf_prom` | Gasto promedio mensual en gas ($ CLP 2022) |
| `share_gas_prom` | Share promedio gasto gas / ingreso total |
| `pct_usa_gas_epf` | Proporción de hogares con gasto en gas > 0 |
| `gasto_gas_2024` | Gasto deflactado a pesos 2024 (`× IPC_FACTOR`) |

### 5. Inflación/deflación EPF 2022 → 2024

La IX EPF tiene como período de referencia **junio de 2022**.
La CASEN 2024 corresponde a **noviembre de 2024**.

El factor de inflación/deflación se obtiene del IPC general publicado por el INE
https://calculadoraipc.ine.cl/
```
IPC_FACTOR = 1.147   # +14,7% acumulado jun-2022 → nov-2024
```

> **Nota:** este factor debe actualizarse si se utiliza una fecha de referencia
> distinta. Las series IPC mensuales están disponibles en el sitio del INE.

### 6. Estimación de gasto en gas para hogares CASEN

Cada hogar CASEN recibe el `share_gas_prom` de su quintil (calculado en EPF).
El gasto estimado se calcula como:

```
gasto_gas_estimado = share_gas_prom × ingreso_total_hogar (CASEN)
```

Esta estimación refleja lo que un hogar de ese nivel de ingreso *destina
típicamente* al gas, no lo que ese hogar específico gasta (dato no disponible
en CASEN).

---

## Outputs

| Archivo | Descripción |
|---|---|
| `data/processed/hogares_ingreso_gas.csv` | Un hogar CASEN por fila con ingresos y estimación de gasto en gas |
| `data/processed/referencia_epf_quintiles.csv` | Tabla EPF con gasto en gas y share por quintil |

### Columnas de `hogares_ingreso_gas.csv`

| Columna | Descripción |
|---|---|
| `folio` | Identificador del hogar (CASEN) |
| `quintil` | Quintil de ingreso per cápita (1=más bajo, 5=más alto) |
| `ingreso_total_hogar` | Ingreso total corregido mensual del hogar ($ CLP 2024) |
| `ingreso_autonomo_hogar` | Ingreso autónomo corregido mensual del hogar |
| `ingreso_trabajo_hogar` | Ingreso del trabajo corregido mensual del hogar |
| `ingreso_percapita` | Ingreso total per cápita corregido del hogar |
| `ingreso_promedio_persona` | Media de ingresos individuales dentro del hogar |
| `n_personas` | Número de personas en el hogar |
| `gasto_electricidad` | Monto pagado por electricidad el mes pasado (CASEN, $ CLP 2024) |
| `combustible_cocina` | Tipo de combustible para cocinar (v34a: 1=gas licuado, 2=gas red…) |
| `combustible_calefaccion` | Tipo de combustible para calefacción (v34b) |
| `combustible_agua_caliente` | Tipo de combustible para agua caliente (v34c) |
| `usa_gas` | Hogar usa gas licuado o de red en al menos un uso |
| `gasto_gas_2024` | Gasto promedio en gas de su quintil EPF deflactado a 2024 |
| `share_gas_prom` | Proporción promedio gasto gas / ingreso de su quintil (EPF) |
| `pct_usa_gas_epf` | % de hogares con gasto en gas en su quintil (EPF) |
| `gasto_gas_estimado` | Estimación de gasto en gas: `share_gas_prom × ingreso_total_hogar` |

---

## Limitaciones

1. **Distancia temporal:** EPF 2022 y CASEN 2024 tienen una brecha de ~2 años.
   Los patrones de consumo de gas pueden haber cambiado, especialmente por
   variaciones en tarifas y programas de subsidio energético.

2. **Estimación a nivel de quintil:** el `gasto_gas_estimado` es una imputación
   del promedio del quintil, no una medición directa del hogar.

3. **Muestras independientes:** EPF y CASEN no comparten hogares; la combinación
   es estadística (por quintil), no a nivel individual.

4. **IPC general vs. IPC energía:** se usa el IPC general como deflactor.
   El IPC específico de energía podría diferir según la variación de tarifas
   de gas reguladas y de mercado.
