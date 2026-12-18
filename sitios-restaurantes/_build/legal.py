import html, os
e = html.escape
def legal_page(p, x, digits, wa):
    n = e(p['full']); addr = e(p['address']); tel = e(p['phone'])
    t = p['theme']
    F = '<mark>[completar]</mark>'
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Aviso de privacidad y términos · {n}</title><meta name="robots" content="noindex">
<link href="https://fonts.googleapis.com/css2?family={p['fonts']}&display=swap" rel="stylesheet">
<style>:root{{--bg:{t['bg']};--ink:{t['ink']};--accent:{t['accent']}}}*{{box-sizing:border-box;margin:0}}
body{{background:var(--bg);color:var(--ink);font-family:{t['font']};line-height:1.75;font-size:17px}}
header{{padding:28px 6vw;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid color-mix(in srgb,var(--ink) 14%,transparent)}}
header a{{color:inherit;text-decoration:none;font-family:{t['head']};font-weight:800;font-size:22px}}
nav a{{font-family:inherit!important;font-size:15px!important;font-weight:600!important;margin-left:18px;opacity:.75}}
main{{max-width:820px;margin:auto;padding:60px 6vw 120px}}
h1{{font-family:{t['head']};font-size:clamp(36px,5vw,56px);line-height:1.05;margin-bottom:10px}}
h2{{font-family:{t['head']};font-size:28px;margin:70px 0 14px;padding-top:20px;border-top:3px solid var(--accent)}}
h3{{font-size:18px;margin:28px 0 6px}}
p,li{{opacity:.9;margin-bottom:10px}}ul{{padding-left:22px}}
.meta{{opacity:.6;font-size:14px}}a{{color:var(--accent)}}mark{{background:color-mix(in srgb,var(--accent) 25%,transparent);color:inherit;padding:0 4px;border-radius:4px}}
.box{{background:color-mix(in srgb,var(--accent) 10%,transparent);border-left:4px solid var(--accent);padding:18px 22px;border-radius:10px;margin:20px 0}}
</style></head><body>
<header><a href="{p['slug']}.html">← {e(p['name'])}</a><nav><a href="#privacidad">Privacidad</a><a href="#terminos">Términos</a><a href="#cookies">Cookies</a></nav></header>
<main>
<h1>Aviso de privacidad, términos y cookies</h1>
<p class="meta">Última actualización: {F} · Los campos marcados {F} los debe llenar el negocio.</p>

<h2 id="privacidad">Aviso de privacidad integral</h2>
<p>Este aviso se emite conforme a la Ley Federal de Protección de Datos Personales en Posesión de los Particulares vigente en México y demás disposiciones aplicables.</p>
<h3>1. Responsable</h3>
<p><b>{n}</b> (en adelante, “el Responsable”), con nombre o razón social {F}, RFC {F}, y domicilio en {addr}, es responsable del tratamiento de sus datos personales. Contacto: teléfono y WhatsApp <a href="tel:+{digits}">{tel}</a>, correo electrónico {F}.</p>
<h3>2. Datos personales que recabamos</h3>
<p>Este sitio web <b>no tiene formularios ni cuentas de usuario</b>. Solo recabamos los datos que usted nos da directamente al llamarnos, escribirnos por WhatsApp o visitarnos:</p>
<ul><li>Nombre.</li><li>Número de teléfono.</li><li>Domicilio de entrega, si pide servicio a domicilio.</li><li>Detalles del pedido o reservación (fecha, hora, número de personas, platillos).</li><li>Datos de facturación (nombre o razón social, RFC, régimen fiscal, código postal y correo), solo si solicita factura.</li></ul>
<p>No recabamos datos personales sensibles. Si nos informa de alguna alergia o restricción alimentaria para preparar su pedido, la usaremos solo para ese fin y no la guardaremos.</p>
<h3>3. Finalidades</h3>
<p><b>Finalidades primarias</b> (necesarias para el servicio): atender y confirmar pedidos y reservaciones; hacer entregas; responder dudas, quejas o sugerencias; emitir facturas; cumplir obligaciones legales y fiscales.</p>
<p><b>Finalidades secundarias</b> (no son necesarias): enviarle promociones, menú del día o novedades por WhatsApp. Si no desea que usemos sus datos para esto, avísenos en cualquier momento al {tel} o escribiendo “BAJA” por WhatsApp. Negarse no afecta el servicio que le damos.</p>
<h3>4. Transferencias</h3>
<p>No vendemos ni compartimos sus datos con terceros, salvo: (a) el Servicio de Administración Tributaria (SAT) y el proveedor de facturación para emitir facturas, y (b) autoridades que lo requieran conforme a la ley. Estas transferencias no requieren su consentimiento según la ley.</p>
<p>Al usar WhatsApp, sus mensajes también se rigen por las políticas de privacidad de WhatsApp (Meta).</p>
<h3>5. Derechos ARCO y revocación del consentimiento</h3>
<p>Usted puede <b>Acceder</b> a sus datos, <b>Rectificarlos</b>, <b>Cancelarlos</b> u <b>Oponerse</b> a su uso (derechos ARCO), así como revocar su consentimiento o limitar el uso de sus datos. Envíe su solicitud al correo {F} o por WhatsApp al {tel}, con: su nombre y un medio para responderle; una copia de su identificación (o la de su representante legal); qué derecho quiere ejercer y sobre qué datos. Le responderemos en un máximo de 20 días hábiles y, si procede, haremos efectivo el cambio en los 15 días hábiles siguientes.</p>
<h3>6. Conservación</h3>
<p>Guardamos sus datos solo el tiempo necesario para las finalidades descritas y el que exijan las leyes fiscales. Después los eliminamos de forma segura.</p>
<h3>7. Medidas de seguridad</h3>
<p>Aplicamos medidas administrativas, técnicas y físicas razonables para proteger sus datos contra daño, pérdida, alteración o uso no autorizado.</p>
<h3>8. Cambios a este aviso</h3>
<p>Cualquier cambio se publicará en esta misma página, con su fecha de actualización.</p>
<h3>9. Autoridad</h3>
<p>Si considera que su derecho a la protección de datos fue vulnerado, puede acudir a la autoridad competente en materia de protección de datos personales en México.</p>
<div class="box"><b>Aviso de privacidad simplificado.</b> {n} usa su nombre, teléfono, domicilio y datos del pedido para atender pedidos, reservaciones y facturas y, si usted lo acepta, para enviarle promociones. Puede negarse a las promociones o ejercer sus derechos ARCO al {tel}. Consulte este aviso completo en esta página.</div>

<h2 id="terminos">Términos y condiciones</h2>
<h3>Uso del sitio</h3><p>Este sitio es informativo: muestra el menú, la ubicación, el horario y las formas de contacto de {n}. El uso del sitio es gratuito y no requiere registro.</p>
<h3>Precios y menú</h3><p>Los precios están en pesos mexicanos (MXN) e <b>incluyen IVA</b>. Pueden cambiar sin previo aviso y la disponibilidad de los platillos puede variar. El precio válido es el que se confirma al hacer el pedido o en el establecimiento. Las imágenes son ilustrativas.</p>
<h3>Pedidos y reservaciones</h3><p>Los pedidos y reservaciones hechos por teléfono o WhatsApp se consideran confirmados solo cuando el negocio los confirma. Formas de pago aceptadas: {F}.</p>
<h3>Alergias</h3><p>Si tiene alergias o restricciones alimentarias, avísenos antes de ordenar. En nuestra cocina se manejan ingredientes que pueden contener alérgenos{' como mariscos, ' if p['slug']=='bahia-43' else ' como '}leche, gluten, huevo y nueces.</p>
<h3>Propiedad intelectual</h3><p>El nombre, logotipo, textos e imágenes del sitio pertenecen a {n} o se usan con autorización, y no pueden copiarse sin permiso.</p>
<h3>Enlaces a terceros</h3><p>El sitio enlaza a servicios de terceros (WhatsApp, Google Maps). {n} no es responsable de su contenido ni de sus políticas.</p>
<h3>Quejas</h3><p>Para cualquier queja o aclaración, comuníquese al {tel}. Como consumidor, también puede acudir a la Procuraduría Federal del Consumidor (PROFECO).</p>
<h3>Ley aplicable</h3><p>Estos términos se rigen por las leyes de los Estados Unidos Mexicanos. Cualquier controversia se resolverá ante los tribunales competentes de Puebla, Puebla.</p>

<h2 id="cookies">Política de cookies</h2>
<p>Este sitio <b>no usa cookies propias de publicidad ni de rastreo</b>. Solo usa:</p>
<ul><li><b>Almacenamiento local de su navegador</b>, para recordar si ya aceptó el aviso de cookies.</li>
<li><b>Google Fonts</b>, para mostrar los tipos de letra. Google puede recibir su dirección IP al cargarlas.</li>
<li><b>Google Maps</b>, que solo se carga si usted pulsa “Ver mapa”. Google puede usar cookies propias según su política de privacidad.</li></ul>
<p>Puede borrar o bloquear las cookies desde la configuración de su navegador.</p>
</main></body></html>"""
