# =============================
# ❇️ APP con Pestañas (tabs)
# =============================

#cargamos librerias
import streamlit as st
import pandas as pd
import numpy as np
import sqlite3
import altair as alt

# --- CONFIGURACIÓN GENERAL ---
st.set_page_config(page_title="Tablero Financiero", layout="wide")
st.title("📊 Tablero Financiero — Asociación")

# --- CONEXIÓN A LA BASE DE DATOS ---
conn = sqlite3.connect("contabilidad.db")

# ===========================
#  🔹 BARRA LATERAL (solo info)
# ===========================
st.sidebar.header("Panel de opciones")
st.sidebar.write("Usa las **pestañas** para navegar por cada consulta.")

# ===========================
#  🔹 PESTAÑAS
# ===========================
tab1, tab2, tab3 = st.tabs([
    "💰 Q1 · Caja mensual",
    "💸 Q2 · Top 10 egresos (Caja)",
    "🤝 Q3 · Ingresos por socio (CXC)"
])

# ===========================
#  💰 Q1 · Caja mensual
# ===========================
with tab1:
    st.subheader("💰 Consulta Caja Mensual (Q1)")

    with st.form("form_caja_mensual"):
        st.markdown("Selecciona los parámetros de consulta:")

        anio = st.selectbox(
            "Selecciona el año",
            [2020, 2022, 2023, 2024, 2025],
            index=4,
            key="anio_q1"
        )

        meses = st.multiselect(
            "Selecciona los meses a consultar",
            options=list(range(1, 13)),
            format_func=lambda x: [
                "Enero","Febrero","Marzo","Abril","Mayo","Junio",
                "Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"
            ][x-1],
            default=[1, 2, 3],
            key="meses_q1"
        )

        boton = st.form_submit_button("Mostrar resultados")

    if boton:
        if not meses:
            st.warning("Por favor selecciona al menos un mes.")
        else:
            tabla = f"caja{anio}"
            placeholders = ",".join("?" * len(meses))

            cursor = conn.cursor()
            cursor.execute(f"PRAGMA table_info({tabla})")
            cols = [c[1].lower() for c in cursor.fetchall()]

            if "entrada" in cols and "salida" in cols:
                col_ingreso = "entrada"
                col_egreso = "salida"
            elif "prestamo" in cols and "abono" in cols:
                col_ingreso = "prestamo"
                col_egreso = "abono"
            else:
                st.error(f"No se encontraron columnas de ingresos/egresos en la tabla {tabla}.")
                st.stop()

            query = f"""
            SELECT 
                CAST(strftime('%m', fecha) AS INTEGER) AS mes,
                SUM({col_ingreso}) AS total_ingresos,
                SUM({col_egreso}) AS total_egresos
            FROM {tabla}
            WHERE CAST(strftime('%m', fecha) AS INTEGER) IN ({placeholders})
            GROUP BY mes
            ORDER BY mes;
            """

            df = pd.read_sql_query(query, conn, params=meses)

            if df.empty:
                st.warning("No hay datos para los meses seleccionados.")
            else:
                nombres_meses = [
                    "Enero","Febrero","Marzo","Abril","Mayo","Junio",
                    "Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"
                ]
                df["mes_nombre"] = df["mes"].apply(lambda x: nombres_meses[x-1])

                st.subheader(f"Resultados de {anio}")
                st.dataframe(df, use_container_width=True)

                col1, col2 = st.columns(2)

                with col1:
                    chart_ingresos = alt.Chart(df).mark_bar(color='green').encode(
                        x=alt.X('mes_nombre:N', title='Mes'),
                        y=alt.Y('total_ingresos:Q', title='Total de Ingresos'),
                        tooltip=['mes_nombre', 'total_ingresos']
                    ).properties(title=f'Ingresos por mes ({anio})', height=400)
                    st.altair_chart(chart_ingresos, use_container_width=True)

                with col2:
                    chart_egresos = alt.Chart(df).mark_bar(color='red').encode(
                        x=alt.X('mes_nombre:N', title='Mes'),
                        y=alt.Y('total_egresos:Q', title='Total de Egresos'),
                        tooltip=['mes_nombre', 'total_egresos']
                    ).properties(title=f'Egresos por mes ({anio})', height=400)
                    st.altair_chart(chart_egresos, use_container_width=True)

                st.markdown("""
                *Conclusión:*  
                Para el primer trimestre de 2025 (enero–marzo) se observa el desempeño inicial del año. El patrón mensual permite identificar el mes con mayor presión de egresos y el de mayor dinamismo de ingresos, 
                orientando las acciones de corto plazo: anticipar pagos en el mes más cargado, programar compras no urgentes en el mes más holgado y reforzar la gestión de cobro previo al mes con mayores salidas. 
                Con esta lectura, el trimestre sirve como línea base para ajustar presupuestos y metas de flujo de caja del resto del año
                """)

# ===========================
#  💸 Q2 · Top 10 egresos (Caja)
# ===========================
with tab2:
    st.subheader("💸 Q2 — Top 10 egresos (Caja)")

    with st.form("form_top_egresos"):
        st.markdown("Selecciona el rango de fechas para analizar los egresos:")

        anio_q2 = st.selectbox(
            "Selecciona el año",
            [2020, 2021, 2022, 2023, 2024, 2025],
            index=5,
            key="anio_q2_select"
        )

        start_date = st.date_input("Fecha inicio", value=pd.to_datetime(f"{anio_q2}-01-01"))
        end_date = st.date_input("Fecha fin", value=pd.to_datetime(f"{anio_q2}-12-31"))
        boton_q2 = st.form_submit_button("Mostrar resultados")

    if boton_q2:
        tabla = f"caja{anio_q2}"

        cursor = conn.cursor()
        cursor.execute(f"PRAGMA table_info({tabla})")
        cols = [c[1] for c in cursor.fetchall()]
        lower_cols = [c.lower() for c in cols]

        # detectar columna detalle/concepto
        posibles_conceptos = ["detalle", "concepto", "descripcion", "categoria", "categoría", "column2", "caja"]
        col_detalle = next((c for c in cols if c.lower() in posibles_conceptos), None)

        if not col_detalle:
            st.error(f"No se encontró columna de concepto/detalle en {tabla}.")
            st.stop()

        # detectar columna egreso
        if "salida" in lower_cols:
            col_egreso = cols[lower_cols.index("salida")]
        elif "abono" in lower_cols:
            col_egreso = cols[lower_cols.index("abono")]
        else:
            st.error(f"No se encontró columna de egresos (salida/abono) en {tabla}.")
            st.stop()

        query = f"""
        SELECT {col_detalle} AS concepto,
               SUM({col_egreso}) AS total_egresos
        FROM {tabla}
        WHERE date(fecha) BETWEEN date(?) AND date(?)
        GROUP BY {col_detalle}
        ORDER BY total_egresos DESC
        LIMIT 10;
        """
        df_q2 = pd.read_sql_query(query, conn, params=(start_date, end_date))

        if df_q2.empty:
            st.warning("No se encontraron egresos en ese rango de fechas.")
        else:
            st.dataframe(df_q2, use_container_width=True)
            chart_q2 = alt.Chart(df_q2).mark_bar(color="red").encode(
                x=alt.X("total_egresos:Q", title="Total Egresos"),
                y=alt.Y("concepto:N", sort='-x', title="Concepto / Detalle"),
                tooltip=["concepto", alt.Tooltip("total_egresos:Q", format=",")]
            ).properties(
                title=f"Top 10 egresos — {anio_q2}",
                height=500
            )
            st.altair_chart(chart_q2, use_container_width=True)
            st.markdown("""
            *Conclusión:*  
           Al destacar los conceptos más costosos, el gráfico ayuda a identificar rubros críticos, diferenciar gastos recurrentes de puntuales y definir medidas como tope presupuestal, 
           calendarización de pagos y auditoría de los ítems líderes
            """)

# ===========================
#  🤝 Q3 · Ingresos por socio (CXC)
# ===========================
with tab3:
    st.subheader("👥 Q3 — Ingresos por socio (CXC)")

    # Detectar tablas CXC válidas
    cur = conn.cursor()
    tablas = [row[0] for row in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'cxc%';"
    ).fetchall()]
    tablas_validas = []
    for t in tablas:
        cols = [c[1].lower() for c in cur.execute(f"PRAGMA table_info({t})").fetchall()]
        if all(col in cols for col in ["fecha", "socio", "entrada"]):
            tablas_validas.append(t)

    if not tablas_validas:
        st.error("No se encontraron tablas CXC con columnas (fecha, socio, entrada).")
    else:
        union_base = " UNION ALL ".join(
            [f"SELECT date(fecha) AS fecha, socio, CAST(entrada AS REAL) AS ingreso FROM {t}" for t in tablas_validas]
        )

        # Rango sugerido
        df_rango = pd.read_sql_query(
            f"SELECT MIN(fecha) AS minf, MAX(fecha) AS maxf FROM ({union_base})", conn
        )
        minf = pd.to_datetime(df_rango.loc[0, "minf"]).date() if not df_rango.empty else None
        maxf = pd.to_datetime(df_rango.loc[0, "maxf"]).date() if not df_rango.empty else None

        with st.form("form_ingresos_cxc"):
            st.markdown("Selecciona los parámetros de consulta:")

            fecha_inicio, fecha_fin = st.date_input(
                "Rango de fechas",
                value=(minf, maxf) if (minf and maxf) else None,
                key="rango_q3"
            )

            df_socios = pd.read_sql_query(
                f"SELECT DISTINCT socio FROM ({union_base}) WHERE socio IS NOT NULL AND socio <> '' ORDER BY socio;",
                conn
            )
            opciones_socios = ["Todos"] + df_socios["socio"].astype(str).tolist()
            socio_sel = st.selectbox("Socio", opciones_socios, index=0, key="socio_q3")

            boton_q3 = st.form_submit_button("Mostrar resultados")

        if boton_q3:
            if not (fecha_inicio and fecha_fin):
                st.warning("Selecciona un rango de fechas válido.")
            else:
                s = pd.to_datetime(fecha_inicio).strftime("%Y-%m-%d")
                e = pd.to_datetime(fecha_fin).strftime("%Y-%m-%d")






                if socio_sel == "Todos":
                    sql = f"""
                    WITH base AS ({union_base}),
                    filtrado AS (
                      SELECT * FROM base
                      WHERE fecha >= ? AND fecha <= ? AND ingreso > 0
                    )
                    SELECT COALESCE(socio,'Sin socio') AS socio, SUM(ingreso) AS total_ingresos
                    FROM filtrado
                    GROUP BY socio
                    ORDER BY total_ingresos DESC;
                    """
                    df_cxc = pd.read_sql_query(sql, conn, params=[s, e])

                    if df_cxc.empty:
                        st.warning("No hay datos para los filtros seleccionados.")
                    else:
                        st.dataframe(df_cxc, use_container_width=True)
                        chart = alt.Chart(df_cxc).mark_bar().encode(
                            x=alt.X('socio:N', sort='-y', title='Socio'),
                            y=alt.Y('total_ingresos:Q', title='Total ingresos'),
                            tooltip=['socio', alt.Tooltip('total_ingresos:Q', format=',')]
                        ).properties(title=f'Concentración de ingresos por socio ({s} a {e})', height=420)
                        st.altair_chart(chart, use_container_width=True)
                        st.markdown(""""
                        *Conclusión:*  
                       La línea temporal permite seguir la evolución de aportes del socio en el tiempo, detectando picos, periodos de inactividad y patrones estacionales útiles para programar recordatorios, 
                       acuerdos de pago y acciones de fidelización.
                        """)

                else:
                    sql = f"""
                    WITH base AS ({union_base}),
                    filtrado AS (
                      SELECT * FROM base
                      WHERE fecha >= ? AND fecha <= ? AND ingreso > 0 AND socio = ?
                    )
                    SELECT fecha, SUM(ingreso) AS total_dia
                    FROM filtrado
                    GROUP BY fecha
                    ORDER BY fecha;
                    """
                    df_cxc = pd.read_sql_query(sql, conn, params=[s, e, socio_sel])

                    if df_cxc.empty:
                        st.warning("No hay datos para ese socio en el rango seleccionado.")
                    else:
                        df_cxc["fecha"] = pd.to_datetime(df_cxc["fecha"])
                        st.dataframe(df_cxc, use_container_width=True)
                        chart = alt.Chart(df_cxc).mark_line(point=True).encode(
                            x=alt.X('fecha:T', title='Fecha'),
                            y=alt.Y('total_dia:Q', title='Ingresos del día'),
                            tooltip=[alt.Tooltip('fecha:T', title='Fecha'), alt.Tooltip('total_dia:Q', title='Ingresos', format=',')]
                        ).properties(title=f'Evolución de ingresos — {socio_sel} ({s} a {e})', height=420)
                        st.altair_chart(chart, use_container_width=True)
                        st.markdown("""
                        *Conclusión:*  
                       La línea temporal permite seguir la evolución de aportes del socio en el tiempo, detectando picos, periodos de inactividad y patrones estacionales útiles para programar recordatorios, 
                       acuerdos de pago y acciones de fidelización.
                        """)
                        
                        


