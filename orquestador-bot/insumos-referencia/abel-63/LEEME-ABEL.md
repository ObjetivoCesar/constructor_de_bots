# Abel · La misma tarjeta de principio a fin

ActivaQR / Contacto Digital · Propuesta visual 01 · 2 de enero de 2027 · Revisión interna

Abel, prepara una plantilla web alternativa para Contacto Digital. La persona debe reconocer la misma tarjeta al construirla con el bot y al abrir la vista web de entrega. Conserva la plantilla vigente. Trabaja primero con datos de prueba y devuelve una comparación antes de cualquier sustitución.

![Edición de identidad en el prototipo local](paso-1280-1.png)

## 01 · Lo primero que necesitamos de ti

Identifica el archivo o componente que hoy dibuja la ficha web al abrir el enlace o QR. Confirma si esa superficie existe para Contacto Digital y dónde vive. César mencionó ActiveCampaign. La grabación muestra activaqr.com y la documentación del proyecto identifica a ActivaQR. Confirma el destino antes de modificar una plantilla. No se presupone una integración con ActiveCampaign.

Si el enlace actual descarga directamente el .vcf, conserva esa ruta. Devuelve la muestra de la plantilla en local e indica en qué vista web existente se podría usar. Crear una página pública adicional requeriría una decisión aparte.

El encargo se limita a presentación. Mantén los contratos, campos, permisos, enlaces, descarga y acciones que ya existen. Sin backend nuevo, migraciones, pagos, cambios de dominio ni activación de otros productos. Si falta un dato en la interfaz actual, documenta el límite y muestra el estado sin ese dato.

## 02 · Qué rescatar de los videos

![Portada pública de El Matti a los 27,5 segundos](el-matti.jpg)

El Matti ya tiene identidad. El fuego, la comida y el fondo oscuro cuentan de qué negocio se trata. En la portada, marca, eslogan, foto y llamada al pedido compiten en la misma columna. En la ficha de una persona queremos que el ojo encuentre primero el rostro, luego el nombre y después la actividad. El Matti sirve para comparar composición. Su carta y carrito quedan fuera del encargo.

![Cuatro secuencias de referencia. Leer cada fila de izquierda a derecha](referencias.jpg)

Fila 1 · 10.03.43 AM, 10–32 s. Mira cómo el retrato pasa de protagonista a recordatorio reconocible. Conserva esa continuidad durante la revisión. Evita una pantalla de celebración que parezca confirmar un guardado.

Fila 2 · 10.03.55 AM (1), 8–23 s. El marco, el aire y la posición de la acción hacen que la fotografía parezca elegida para la escena. La muestra toma de aquí el arco y el ritmo tranquilo. El nombre debe poder crecer a dos o más líneas.

Fila 3 · 10.03.55 AM, 53–56 s. La decisión se entiende al ver su efecto. Mientras alguien corrige el nombre, actualiza ese texto en su sitio sin volver a montar la tarjeta ni quitar el foco del teclado.

Fila 4 · 9.44.44 AM, 22–28 s. Mantén estables los controles mientras cambia el contenido. El fondo decorativo y los rótulos de edición externos al teléfono son recursos del reel. No los dibujes sobre la ficha.

## 03 · Recorrido de referencia

![Primero la imagen](paso-390-0.png)
![Después el nombre y la actividad](paso-390-1.png)
![Revisión con datos ficticios](paso-390-3.png)

La zona azul es la plantilla que compartimos. El panel crema es la herramienta de construcción de ALL. En la web de entrega se retiran el editor, el indicador de pasos y los datos de ejemplo. Bajo la misma ficha se conserva la acción real que ya permita la página, por ejemplo «Descargar contacto». No añadir una acción inexistente.

En la demostración se cambia el apellido de Vera a Ríos. El rostro se mantiene y la revisión conserva la corrección. Los valores son ficticios. El retrato es un fotograma de estudio. Sustituirlo por material autorizado antes de cualquier uso público.

## 04 · Una única fuente visual

Proponemos que Abel entregue una pieza de interfaz reutilizable con su hoja de estilos y sus recursos locales. ALL la montaría en el editor y ActivaQR en su plantilla web. La misma versión debe dibujar la ficha en ambos sitios. Evitar dos implementaciones mantenidas a mano. Si los entornos son diferentes, exportar el mismo componente como JavaScript y CSS estáticos, sin llamadas propias al servidor.

Nombre de trabajo para la comparación · contacto-editorial-v1. Identifica una revisión de diseño, sin añadir columnas o campos al backend. La referencia inicial está en contacto.html, dentro de la carpeta apps/laboratorio-63 del paquete. Abre el archivo en el navegador. La sección #card y sus estilos muestran la composición. La función render ilustra la edición local. Es una maqueta con campos parciales, no un reemplazo del componente actual.

Datos de entrada propuestos para una prueba común. Usar los nombres equivalentes del contrato ya disponible. El modo de imagen es una preferencia visual local de la muestra. Si el sistema no lo conserva, elegir el mismo encuadre seguro en ambas vistas y quitar la opción de encuadre de la versión integrada.

```json
{
  "nombre": "Joaquín Ríos",
  "empresa": "",
  "profesion": "Maestro barbero",
  "telefono": "+593 00 000 0000",
  "correo": "joaquin@example.com"
}
```

Identidad · Si existe empresa, usarla como título y mantener el nombre de la persona en el detalle. Si no existe, usar nombre. Conservar la composición actual de profesión, cargo y ciudad cuando estén disponibles. Ocultar los vacíos. Mantener dirección, web y redes autorizadas en el detalle aunque la maqueta sea más corta.

Imagen · Portada con arco para un retrato encuadrado. Para una fachada o logo, mostrar la imagen completa con márgenes. Sin foto, usar iniciales. La imagen temporal del navegador solo sirve para probar. Si la entrega no puede incluirla, avisar junto a la imagen y mostrar la revisión definitiva sin ella. Nunca usar un comprobante como foto. Respetar la visibilidad del correo y de los demás campos.

Estilo · Azul #071C38, acento #64DBFF, fondo del editor #FAF7F0 y detalle cálido #F6D69D. Nombre en Georgia y controles en Segoe UI con alternativas locales. A 390 px, nombre de 31 px y retrato de 125 × 158 px. Para comparar usar el mismo ancho de ficha, no el ancho total del monitor.

Movimiento · Entrada del retrato desde escala 0,94 a 1. Textos desde 10 px más abajo hasta su lugar. Duración 250 ms, escalonados 40 ms, curva cubic-bezier(.23,1,.32,1). Cambios de paso en 240 ms. Al teclear, actualizar de inmediato. Con movimiento reducido mostrar el resultado directamente. Evitar animar todo el fondo o esperar para habilitar el botón.

## 05 · Prueba de aceptación entre los dos equipos

1. Usar el mismo juego de datos y la misma foto en las dos vistas web. Capturar el área de la ficha a 320, 390 y 430 px de ancho con la misma escala, navegador y fuentes. Desactivar movimiento para la comparación.
2. Superponer ambas capturas al 50 %. El marco, el recorte, los saltos de línea, la jerarquía, los colores y el orden deben coincidir. Separar los controles de edición y entrega antes de comparar. Si aparece doble contorno, registrar la diferencia.
3. Repetir con nombre largo, una empresa con titular, logo horizontal, imagen ausente, foto únicamente local, profesión vacía y correo privado. Comprobar que no aparezcan datos ocultos, recortes del logo ni desplazamiento lateral.
4. Revisar una corrección, volver y reabrir. Confirmar que se mantiene la última versión de los datos. Probar teclado móvil, reducción de movimiento y carga fallida de foto.
5. Con un .vcf de prueba ya disponible, comparar los campos que admite la entrega y su visibilidad. La agenda del teléfono elige tipografía, disposición y acciones. No prometer que importará animaciones o el diseño de la web. Descargar tampoco demuestra que el contacto se guardó.

Devuélvenos la ubicación de la plantilla, versión, archivos reutilizables, forma de abrir la muestra, capturas emparejadas y diferencias pendientes. La revisión personal de César precede a cualquier integración. Este documento no autoriza despliegue.

## Prompt para el editor de Abel

Localiza la plantilla de Contacto Digital y confirma el destino real con el equipo. En una copia local aislada, crea una variante visual conforme a este documento. Extrae una ficha reutilizable sin dependencias de red que reciba únicamente datos visibles ya disponibles. Usa contacto.html como muestra de dirección artística. Conserva la funcionalidad vigente. Devuelve la misma pieza que podrá consumir ALL, la comparación visual y los límites encontrados. Si falta una superficie web o un campo, detalla el problema y detente en la muestra local. No modifiques el backend ni reemplaces la plantilla actual.
