# Catálogo de Máquinas y Acuerdos de Nivel de Servicio (SLA)
**Empresa:** Industrias Metálicas del Sur S.L.
**Última actualización:** Diciembre 2026

Este documento define las máquinas críticas de la planta, su pertenencia a líneas de producción, si constituyen un cuello de botella en el flujo productivo, su criticidad base (escala de 1 a 4, donde 4 es máxima criticidad) y el SLA máximo de resolución en horas.

| Código Máquina | Nombre de la Máquina | Línea de Producción | Cuello de Botella | Criticidad Base (1-4) | SLA Máximo (horas) | Observaciones Operativas |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `MAQ-PR04` | Prensa Hidráulica 4 | Línea 2 - Estampación | **Sí** | 4 | 4 | Parada total detiene el suministro de piezas estampadas a soldadura y montaje. |
| `MAQ-CNC02` | Torno CNC 2 | Línea 1 - Mecanizado | **Sí** | 3 | 8 | Alto volumen de mecanizado de precisión; sin máquina redundante para diámetros > 120 mm. |
| `MAQ-ENV01` | Envasadora Línea 1 | Línea 1 - Embalaje | No | 2 | 24 | Existe capacidad de desvío temporal hacia embalaje manual en turnos de baja demanda. |
| `MAQ-SOL03` | Robot Soldadura 3 | Línea 2 - Soldadura | **Sí** | 4 | 6 | Celda robotizada única para chasis estructurales; cualquier desviación afecta calidad y cadencia. |
| `MAQ-CAL01` | Horno Tratamiento Térmico | Línea 3 - Tratamientos | No | 3 | 12 | Ciclos térmicos por lotes; requiere control estricto de temperatura para evitar rechazo de lote. |
| `MAQ-TRA02` | Cinta Transportadora 2 | Línea 2 - Logística Interna | No | 1 | 48 | Transporte auxiliar entre estaciones; puede suplirse temporalmente con carretilla elevadora. |

## Criterios de Criticidad Base
- **Nivel 4 (Crítica):** Máquina cuello de botella sin alternativa operativa inmediata o con riesgo directo de seguridad/calidad grave. SLA entre 4 y 6 horas.
- **Nivel 3 (Alta):** Máquina esencial en línea principal o proceso térmico crítico. SLA entre 8 y 12 horas.
- **Nivel 2 (Media):** Máquina con alternativa parcial o impacto moderado en el turno. SLA de 24 horas.
- **Nivel 1 (Baja):** Equipo auxiliar con impacto reducido en la producción global. SLA de 48 horas.
