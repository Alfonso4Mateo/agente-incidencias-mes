# Directorio de Encargados y Reglas de Escalado
**Empresa:** Industrias Metálicas del Sur S.L.

Este documento establece los responsables técnicos de mantenimiento por especialidad, sus datos de contacto y las reglas obligatorias de escalado.

## Responsables por Especialidad

| Especialidad | Encargado Titular | Correo Electrónico | Teléfono Interno | Turno Principal |
| :--- | :--- | :--- | :---: | :--- |
| **Hidráulica** | Carlos Mendoza | `cmendoza@ims-sur.es` | Ext. 204 | Mañana / Guardia |
| **Eléctrica/PLC** | Laura Navarro | `lnavarro@ims-sur.es` | Ext. 211 | Mañana / Tarde |
| **Mecánica** | Javier Ortega | `jortega@ims-sur.es` | Ext. 208 | Mañana / Tarde |
| **Térmica** | Elena Serrano | `eserrano@ims-sur.es` | Ext. 219 | Mañana / Guardia |

## Escalado Superior
- **Jefe de Planta:** Roberto Domínguez (`rdominguez@ims-sur.es`, Ext. 101)
- **Responsable de Mantenimiento General:** Marta Morales (`mmorales@ims-sur.es`, Ext. 200)

## Reglas Obligatorias de Escalado
1. **Criticidad Nivel 4 (Crítica):** Todo parte clasificado con urgencia/criticidad 4 debe enviarse al encargado de la especialidad correspondiente **con copia / escalado obligatorio al Jefe de Planta (`rdominguez@ims-sur.es`)**.
2. **SLA Vencido:** Si las horas abiertas de la incidencia superan el `SLA Máximo (horas)` definido en `catalogo_maquinas_sla.md` para esa máquina, se debe escalar obligatoriamente al Jefe de Planta (`rdominguez@ims-sur.es`), independientemente de que su criticidad base inicial fuese 1, 2 o 3.
3. **Máquinas Cuello de Botella:** Para `MAQ-PR04`, `MAQ-CNC02` y `MAQ-SOL03`, si la incidencia lleva más del 75 % de su SLA sin resolver, se debe marcar como **PRIORIDAD DE ESCALADO INMEDIATO** en el asunto del correo.
4. **Confirmación Humana:** Ningún correo de escalado o aviso oficial se enviará automáticamente sin revisión y confirmación explícita del usuario responsable en la aplicación.
