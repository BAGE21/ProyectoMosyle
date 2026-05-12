import streamlit as st
import pandas as pd
import plotly.express as px

# Configuración de la página
st.set_page_config(page_title="Auditoría Mosyle", layout="wide")

st.title("💻 Dashboard de Mantenimiento MacBook (Flota Completa)")
st.markdown("---")

# 1. Subida múltiple de archivos
uploaded_files = st.file_uploader(
    "Sube los reportes de Mosyle (puedes seleccionar los 2 o más archivos a la vez)", 
    type=["csv", "xlsx"],
    accept_multiple_files=True
)

if uploaded_files:
    lista_df = []
    
    try:
        # Procesar cada archivo subido
        for file in uploaded_files:
            if file.name.endswith('.csv'):
                temp_df = pd.read_csv(file)
            else:
                temp_df = pd.read_excel(file)
            lista_df.append(temp_df)
        
        # Unir todos los archivos en un solo DataFrame maestro
        df = pd.concat(lista_df, ignore_index=True)
        
        # Limpieza crítica: quitar espacios en nombres de columnas
        df.columns = df.columns.str.strip()

        # --- PROCESAMIENTO DE COLUMNAS TÉCNICAS ---
        
        # Extraer número de 'HD Available' (Ej: de "50.5 GB" a 50.5)
        if 'HD Available' in df.columns:
            df['Disco_Libre_GB'] = df['HD Available'].astype(str).str.extract('(\d+\.?\d*)').astype(float)
        
        # Extraer número de 'Battery' (Ej: de "85%" a 85)
        if 'Battery' in df.columns:
            df['Bateria_Num'] = df['Battery'].astype(str).str.extract('(\d+)').astype(float)

        # --- MÉTRICAS PRINCIPALES ---
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total MacBooks", len(df))
            
        with col2:
            # Alerta espacio en disco
            if 'Disco_Libre_GB' in df.columns:
                poco_espacio = len(df[df['Disco_Libre_GB'] < 20])
                st.metric("Discos Críticos (<20GB)", poco_espacio, delta="- Riesgo", delta_color="inverse")

        with col3:
            # Alerta batería
            if 'Bateria_Num' in df.columns:
                bat_baja = len(df[df['Bateria_Num'] < 20])
                st.metric("Batería Crítica (<20%)", bat_baja, delta_color="off")
        
        with col4:
            # Conteo de versiones de OS desactualizadas (ejemplo: menores a macOS 14)
            if 'OS Version' in df.columns:
                viejas = len(df[~df['OS Version'].astype(str).str.contains('14|15')])
                st.metric("Sistemas Antiguos", viejas)

        st.markdown("---")

        # --- GRÁFICOS VISUALES ---
        fila_graficos = st.columns(2)

        with fila_graficos[0]:
            st.subheader("📦 Distribución por Modelo")
            if 'Model' in df.columns:
                fig_modelos = px.pie(df, names='Model', hole=0.4, 
                                   color_discrete_sequence=px.colors.qualitative.Safe)
                st.plotly_chart(fig_modelos, use_container_width=True)

        with fila_graficos[1]:
            st.subheader("🖥️ Versiones de macOS detectadas")
            if 'OS Version' in df.columns:
                os_counts = df['OS Version'].value_counts().reset_index()
                os_counts.columns = ['Versión', 'Cantidad']
                fig_os = px.bar(os_counts, x='Versión', y='Cantidad', 
                               text='Cantidad', color='Cantidad')
                st.plotly_chart(fig_os, use_container_width=True)

        # --- SECCIÓN DE ACCIÓN PARA EL TÉCNICO ---
        st.subheader("🚨 Lista Prioritaria de Mantenimiento")
        st.write("Equipos que necesitan revisión de disco o carga de batería hoy:")
        
        # Filtrar equipos con problemas
        filtro_critico = df[(df['Disco_Libre_GB'] < 20) | (df['Bateria_Num'] < 20)]
        
        columnas_finales = ['Device name', 'Serial Number', 'Model', 'HD Available', 'Battery', 'Last beat']
        # Mostrar solo las columnas que existan en el reporte
        existentes = [c for c in columnas_finales if c in df.columns]
        
        st.dataframe(filtro_critico[existentes].sort_values(by='HD Available'), use_container_width=True)

        # Botón para descargar la lista de equipos críticos
        csv_critico = filtro_critico[existentes].to_csv(index=False).encode('utf-8')
        st.download_button("Descargar Reporte de Reparaciones (CSV)", csv_critico, "mantenimiento_urgente.csv", "text/csv")

    except Exception as e:
        st.error(f"Error al procesar los archivos: {e}")
        st.info("Asegúrate de que todos los archivos tengan las mismas columnas.")

else:
    st.info("👋 Por favor, selecciona los 2 archivos de Mosyle para consolidar la flota.")