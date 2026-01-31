import streamlit as st
import json
import time
import pandas as pd

st.set_page_config(page_title="KV Store con TTL y Analítica", layout="centered")

st.title("🗄️ KV Store con TTL y Analítica de Infraestructura")
st.caption("Simulación de caché tipo Redis con observabilidad básica")

TTL_SECONDS = 60

# ------------------------------------
# Inicializar KV Store
# ------------------------------------
if "kv_store" not in st.session_state:
    st.session_state.kv_store = {}

kv_store = st.session_state.kv_store

# ------------------------------------
# Función de limpieza TTL
# ------------------------------------
def limpiar_claves_expiradas():
    ahora = time.time()
    claves_a_borrar = [
        k for k, v in kv_store.items()
        if ahora - v["created_at"] > TTL_SECONDS
    ]
    for k in claves_a_borrar:
        del kv_store[k]
    return len(claves_a_borrar)

# ------------------------------------
# SET
# ------------------------------------
st.subheader("🔐 SET – Guardar datos")

with st.form("set_form"):
    key = st.text_input("Clave (ID Cliente)")
    value_json = st.text_area(
        "Valor (JSON con productos y precio total)",
        height=150,
        placeholder="""
{
  "productos": [
    {"nombre": "Laptop", "precio": 1200},
    {"nombre": "Mouse", "precio": 25}
  ],
  "precio_total": 1225
}
"""
    )

    submitted = st.form_submit_button("Guardar")

    if submitted:
        if not key:
            st.error("❌ La clave no puede estar vacía.")
        else:
            try:
                value = json.loads(value_json)
                kv_store[key] = {
                    "value": value,
                    "created_at": time.time()
                }
                st.success(f"✅ Clave '{key}' guardada con TTL de 60s")
            except json.JSONDecodeError:
                st.error("❌ El valor no es un JSON válido.")

# ------------------------------------
# GET
# ------------------------------------
st.subheader("🔎 GET – Buscar por clave")

search_key = st.text_input("Introduce una clave (ID Cliente)")

if search_key:
    if search_key in kv_store:
        edad = time.time() - kv_store[search_key]["created_at"]
        if edad <= TTL_SECONDS:
            st.success("✅ Clave activa")
            st.json(kv_store[search_key]["value"])
        else:
            st.error("⏱️ La clave está expirada")
    else:
        st.warning("⚠️ La clave no existe")

# ------------------------------------
# Limpieza TTL
# ------------------------------------
st.subheader("🧹 Limpieza TTL")

if st.button("Eliminar claves expiradas"):
    eliminadas = limpiar_claves_expiradas()
    st.info(f"🗑️ Claves eliminadas: {eliminadas}")

# ------------------------------------
# Analítica de Infraestructura
# ------------------------------------
st.subheader("📊 Analítica de Infraestructura (RAM)")

filas = []
total_bytes = 0
ahora = time.time()

for k, v in kv_store.items():
    valor_str = json.dumps(v["value"])
    size_bytes = len(valor_str.encode("utf-8"))
    edad = int(ahora - v["created_at"])
    estado = "Activa" if edad <= TTL_SECONDS else "Expirada"

    total_bytes += size_bytes

    filas.append({
        "ID Cliente": k,
        "Tamaño (bytes)": size_bytes,
        "Edad (s)": edad,
        "Estado": estado
    })

if filas:
    df_analytics = pd.DataFrame(filas)

    # Métrica global
    st.metric(
        label="💾 Tamaño total de la caché (bytes)",
        value=total_bytes
    )

    # Gráfico de consumo por clave
    st.bar_chart(
        df_analytics.set_index("ID Cliente")["Tamaño (bytes)"]
    )

    # Tabla explicativa
    st.dataframe(df_analytics, use_container_width=True)

else:
    st.info("No hay datos en la caché para analizar.")

# ------------------------------------
# Debug opcional
# ------------------------------------
with st.expander("🔍 KV Store interno (debug)"):
    st.json(kv_store)
