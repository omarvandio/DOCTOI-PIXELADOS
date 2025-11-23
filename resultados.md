# 🏆 Entregable Final: Resultados y demo - Pixelados

> **⚠️ Importante:** Este entregable debe completarse antes del **domingo 23 de noviembre a las 11:45 AM** para poder presentar tu proyecto.

---

## ✅ Cómo entregar este documento

1. **Completa todas las secciones** de este archivo con tu solución final, demo y resultados
2. **Asegúrate de incluir:**
   - Link al deck compartido de presentación (Google Slides)
   - Link a tu código (carpeta `/src` de este repo o enlace externo)
   - Link a demo en vivo (si aplica)
3. **Guarda los cambios:**
   - Desde GitHub: Presiona "Commit changes" al terminar de editar
   - Localmente: Ejecuta `git add .` y `git commit -m "Entregable final completo"`
4. **Sube a GitHub:** 
   - Desde GitHub: Automático al hacer commit
   - Localmente: Ejecuta `git push`
5. **Verifica:** Refresca este repositorio en GitHub y confirma que todo esté visible y los enlaces funcionen

> 💡 **Importante:** Este es tu último entregable. Revisa que todos los enlaces funcionen antes de la hora límite.

---

## Integrantes Finales

| Nombre completo | Usuario GitHub | Rol | Especialidad |
|-----------------|----------------|-----|--------------|
| Omar Pacoticona | @omarvandio | Teach Lead | Python  |
| Miluska Romero | @milumon | Frontend Engineer | TypeScript  & Python |
| Luis Kevin | @Manzanito20003 | Backend Engineer | Data & Scraping  |
| Eduardo Condori | @josecondori17 | Backend Engineer | Data & Cloud  |
| Fernando Maylle | @FernandoMaylle | Backend Engineer | Integración y Soporte Técnico  |


---

## 1. ¿Qué hace tu proyecto?

> Describe de manera breve y clara la funcionalidad principal de tu proyecto. ¿Qué problema resuelve y cómo lo hace?


**Tu respuesta:**

Desarrollaremos un sistema inteligente de información médica, basado en un LLM, para acceder a doctores, clínicas y farmacias. El usuario ingresará al sistema y podrá realizar consultas en lenguaje natural. Según las preguntas que formule, nuestro sistema analizará automáticamente el mensaje y, si necesita mayor contexto, solicitará información adicional. Una vez obtenido el contexto necesario, el sistema mostrará de manera automática las clínicas, hospitales o farmacias correspondientes. El usuario también podrá buscar médicos por especialidad. Cada médico presentado deberá estar debidamente registrado y colegiado. La aplicación contará con mecanismos para conectarse con cualquier sistema mediante APIs o, en su defecto, podrá integrarse utilizando nuestro software como servicio. Además, la solución puede personalizarse según las necesidades de cada cliente.

Nuestro enfoque principal es ofrecer una aplicación que permita visualizar de manera organizada la lista de médicos según su especialidad, junto con información relacionada a medicamentos y síntomas. Además, si un médico brinda servicios particulares o a domicilio, la plataforma podrá mostrar esta opción como parte de su perfil, convirtiéndose en una vía adicional de monetización y escalameinto. 

---

## 2. ¿Cómo lo construyeron?

> Explica brevemente las tecnologías y herramientas que utilizaste para construir tu proyecto. ¿Qué frameworks o plataformas empleaste y cómo se integraron?

**Ejemplo:**  
*"Construimos la solución con:"*
- *Web scrapers en Python (Selenium + BeautifulSoup) para extraer datos de 15 sitios web de clínicas*
- *Pipeline ETL con Pandas para limpiar y normalizar información de 5,000+ médicos*
- *Base de datos PostgreSQL para almacenamiento estructurado*
- *API REST con FastAPI para consultas rápidas*
- *Frontend en Next.js con diseño responsivo*
- *Búsqueda semántica con Sentence Transformers para mejorar resultados*
- *Deploy en AWS usando Lambda, RDS y CloudFront*

**Tu respuesta:**

- Frontend: Desarrollado en React con diseño responsivo.
- Backend: Implementado en Python utilizando FastAPI.
- Base de datos: Amazon DynamoDB.
- Scraping: Obtención de datos de médicos, medicinas y farmacias usando Selenium y BeautifulSoup.
- Inteligencia Artificial: Integración de un modelo LLM para interpretar las consultas de los usuarios.
- Despliegue: Implementación en AWS usando Docker sobre una instancia EC2.


---

## 3. ¿Qué desafíos enfrentaron?

> Describe los principales retos y dificultades que encontraron durante el desarrollo del proyecto. ¿Cómo los abordaron y qué soluciones implementaron?

 
**Tu respuesta:**

- Recolección del dataset: La obtención de datos completos y confiables representó uno de los mayores retos del proyecto.
- Ubicación exacta de clínicas: Se presentaron dificultades para obtener coordenadas o direcciones precisas, lo cual afectó la calidad del análisis geográfico.
- Inconsistencias en la información disponible: Parte de los datos presentaba vacíos, formatos distintos o falta de estandarización entre fuentes.
- Validación manual necesaria: Debido a la falta de precisión en ciertos registros, fue necesario realizar verificaciones manuales que incrementaron el tiempo de trabajo.
- Retrasos en el proceso: Los problemas en la recopilación y limpieza de datos generaron demoras en el avance del proyecto.

---

## 4. Demo y presentación

### 🎯 Instrucciones para la presentación (Deck compartido)

Usaremos un deck de Google Slides con permisos de edición por equipos. Tu deck ya fue creado con un template.

Por favor sigue estas indicaciones:
- Usa este link (no crees uno nuevo): **https://docs.google.com/presentation/d/1iYEI2EpJhOYc8qpotoP5segv_Mcv_4fBLe4bmjStbdE/edit?usp=sharing**

Si prefieres hacer tus propias diapositivas fuera del deck, igual transpórtalas al deck compartido antes de la hora límite.

### 📊 Link a tu presentación (solo referencia)

Si tuviste un deck alterno de trabajo: **https://docs.google.com/presentation/d/1iYEI2EpJhOYc8qpotoP5segv_Mcv_4fBLe4bmjStbdE/edit?usp=sharing**

### 💻 Link a tu código
 Repo de frontend: https://github.com/Milumon/Doctoi-Rimac-App


### 🌐 Link a la demo en vivo (si aplica)

Si desplegaste tu aplicación, comparte el enlace aquí.

**[Demo URL:](https://doctoi-789262473509.us-west1.run.app/)** 

 
 

---

## (opcional) ¿De qué logros están orgullosos?

> Menciona los logros más significativos de tu proyecto. ¿Qué resultados obtuvieron que consideran importantes o destacables?

**Ejemplo:**  
*"Estamos orgullosos de:"*
- *Consolidar información de 15 clínicas principales de Lima y 5,000+ médicos*
- *Lograr una precisión de búsqueda del 92% validada con usuarios reales*
- *Reducir el tiempo de búsqueda de doctores de 15 minutos (búsqueda manual) a 30 segundos*
- *Crear una experiencia de usuario intuitiva con 0 capacitación requerida*
- *Implementar la solución completa (backend + frontend + deploy) en solo 3 días*

**Tu respuesta:**

[Describe tus logros principales]

---

## (opcional) ¿Qué aprendieron?

> Comparte los aprendizajes más importantes que adquirieron durante el desarrollo del proyecto. ¿Qué nuevas habilidades o conocimientos obtuvieron?

**Aprendizajes técnicos:**

**Ejemplo:**  
*"Técnicamente aprendimos:"*
- *Web scraping avanzado con manejo de JavaScript dinámico*
- *Optimización de búsquedas con índices y caching*
- *Integración de modelos de NLP para búsqueda semántica*
- *Mejores prácticas para manejo de datos sensibles de salud*
- *Deploy serverless en AWS con arquitectura escalable*

**Aprendizajes de trabajo en equipo:**

**Ejemplo:**  
*"Como equipo aprendimos:"*
- *La importancia de definir un MVP claro desde el inicio*
- *Comunicación constante es clave en hackathons intensivos*
- *Dividir tareas por especialidad acelera el desarrollo*
- *Pair programming ayuda a resolver problemas más rápido*

**Tu respuesta:**

[Describe qué aprendieron]

---

## (opcional) ¿Qué harían con más tiempo? opcional

> Ideas de mejora o próximos pasos si tuvieran 1-3 meses adicionales.

**Ejemplo:**

**Expansión de funcionalidades:**
- Integrar datos de más clínicas (objetivo: 50+ clínicas en todo Perú)
- Agregar sistema de reseñas y ratings de pacientes
- Implementar agendamiento de citas directo desde la plataforma
- Añadir chatbot con IA para asesoría médica básica

**Mejoras técnicas:**
- Implementar scraping en tiempo real con actualización automática
- Añadir machine learning para recomendaciones personalizadas
- Mejorar performance para soportar 10,000+ usuarios concurrentes
- Implementar análisis predictivo de disponibilidad de doctores

**Integraciones:**
- APIs con sistemas de ERP de clínicas
- Integración con seguros de salud para verificar cobertura
- Conectar con farmacias para disponibilidad de medicamentos
- Implementar telemedicina básica

**Tu visión:**

[Describe qué harías con más tiempo]