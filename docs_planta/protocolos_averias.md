# Protocolos de Averías y Análisis de Síntomas MES
**Empresa:** Industrias Metálicas del Sur S.L.

Este manual describe los códigos de alarma emitidos por el sistema MES, los síntomas críticos detectados en las notas de turno de los operarios que **obligan a elevar la urgencia**, y los pasos iniciales de intervención para el equipo de mantenimiento.

---

## 1. `ERR-HYD-108` — Caída de presión en circuito hidráulico principal
- **Especialidad requerida:** Hidráulica
- **Urgencia nominal por defecto:** Media/Alta (Nivel 2 o 3 según máquina)
- **Síntoma agravante en notas de turno:** Si el operario reporta *"ruido metálico al retornar"*, *"golpeteo en el cilindro"* o *"cavitación en bomba"*, existe **riesgo inminente de rotura de válvula proporcional o gripado de bomba hidráulica**. En ese caso, **subir obligatoriamente la urgencia a Nivel 4 (Crítica)** y detener la máquina de inmediato.
- **Pasos iniciales de mantenimiento:**
  1. Verificar nivel y temperatura del aceite hidráulico en el depósito.
  2. Comprobar presión en manómetro de línea principal y estado del filtro de retorno.
  3. Inspeccionar la válvula proporcional y purgar aire del circuito antes de rearmar.

---

## 2. `ERR-PLC-404` — Pérdida de comunicación con autómata / módulo I/O
- **Especialidad requerida:** Eléctrica/PLC
- **Urgencia nominal por defecto:** Alta (Nivel 3; Nivel 4 si la máquina es cuello de botella)
- **Síntoma agravante en notas de turno:** Si se menciona *"olor a quemado en armario eléctrico"*, *"disparo repetido de magnetotérmico"* o *"pantalla HMI congelada con parpadeo"*, **subir urgencia a Nivel 4** por riesgo de cortocircuito o daño en tarjeta CPU.
- **Pasos iniciales de mantenimiento:**
  1. Comprobar alimentación de 24V DC en fuente del bastidor PLC.
  2. Revisar conectores Profinet/Ethernet industrial y LEDs de fallo en el módulo de E/S.
  3. Verificar estado térmico del armario eléctrico y realizar respaldo del programa antes de reiniciar.

---

## 3. `ERR-TMP-210` — Desviación térmica fuera de banda de consigna
- **Especialidad requerida:** Térmica
- **Urgencia nominal por defecto:** Media/Alta (Nivel 3 en hornos; Nivel 2 en equipos auxiliares)
- **Síntoma agravante en notas de turno:** Si el operario indica *"oscilación brusca superior a 25 °C"*, *"humo blanco en zona de quemadores"* o *"alarma simultánea de termopar de seguridad"*, **subir urgencia a Nivel 4** por riesgo de pérdida completa de lote o fallo de seguridad térmica.
- **Pasos iniciales de mantenimiento:**
  1. Contrastar lectura del termopar principal frente al termopar de seguridad.
  2. Revisar relés de estado sólido (SSR) o válvulas modulantes de gas/resistencias.
  3. Verificar cierre hermético de compuertas y estado del aislamiento de cámara.

---

## 4. `ERR-MEC-055` — Sobrecarga de par o vibración anómala en eje/transmisión
- **Especialidad requerida:** Mecánica
- **Urgencia nominal por defecto:** Media (Nivel 2; Nivel 3 en CNC o Robot)
- **Síntoma agravante en notas de turno:** Si aparece *"holgura axial perceptible"*, *"chirrido agudo continuo en rodamiento"*, *"viruta azulada"* o *"desalineación visible de cadena/correa"*, **subir urgencia a Nivel 3 o 4** (Nivel 4 si es cuello de botella) para evitar rotura de husillo o reductor.
- **Pasos iniciales de mantenimiento:**
  1. Medir vibración y temperatura superficial en carcasa de rodamientos y reductor.
  2. Comprobar tensión de correas/cadenas y estado de acoplamientos elásticos.
  3. Verificar lubricación automática y limpiar restos metálicos en guías o husillos.

---

## 5. `ERR-SEN-012` — Fallo de lectura en sensor inductivo o fotocélula de conteo
- **Especialidad requerida:** Eléctrica/PLC
- **Urgencia nominal por defecto:** Baja (Nivel 1; Nivel 2 si bloquea ciclo automático)
- **Síntoma agravante en notas de turno:** Aunque `ERR-SEN-012` parezca un fallo menor de sensor, si el operario reporta *"el actuador golpea el tope final sin frenar"*, *"piezas aplastadas por doble alimentación"* o *"falso positivo que deja la prensa/cizalla habilitada"*, **subir obligatoriamente la urgencia a Nivel 4 (Crítica)** por riesgo mecánico grave y de seguridad laboral.
- **Pasos iniciales de mantenimiento:**
  1. Limpiar lente de fotocélula o cabeza del sensor inductivo y comprobar distancia de detección.
  2. Verificar cableado M12 por posibles cortes o aplastamientos por vibración.
  3. Confirmar señal digital en entrada correspondiente del PLC antes de reanudar marcha.
