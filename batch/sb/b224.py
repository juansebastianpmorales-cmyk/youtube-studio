exec(open("/home/user/youtube-studio/batch/sb.py").read())
write("224-espacio-silencio-3d",[
 S("space",[A("astronaut",-0.5,3,"shock")],"Si una estrella explotara junto a ti en el espacio… no escucharías nada.",label="El espacio",fx=[{"type":"explosion","at":0.5,"pos":[2.4,2,14]}]),
 S("lab",[A("scientist",-0.4,3,"point")],"El sonido necesita algo que vibrar: aire, agua o algo sólido. Así llega hasta tus oídos.",shot="orbit",icons=["🔊","💨","👂"],icons_at=0.4),
 S("space",[A("astronaut",-0.5,3,"think")],"En el espacio casi no hay aire. Es casi un vacío. El sonido no tiene por dónde viajar.",shot="push",big=big("SILENCIO","total",0.45,0.55)),
 S("space",[A("astronaut",-0.5,3,"point"),A("astronaut",0.7,3.4,"wave")],"Por eso los astronautas hablan por radio, aunque estén uno al lado del otro.",shot="crane"),
 S("room",[A("man",-0.4,3,"shrug")],"Así que las explosiones con ruido de las películas espaciales… no son reales.",shot="pan"),
 S("space",[A("kid",-0.4,3,"shrug")],"¿Lo sabías? Dímelo en los comentarios."),
],pub("En el espacio NADIE te oye 🔇🚀 #shorts","En el espacio casi no hay aire, así que el sonido no puede viajar.\n\n#shorts #espacio #ciencia","espacio,sonido,vacio,ciencia,datos curiosos,shorts",["SILENCIO","TOTAL"],"SILENCIO",2))

write("225-pulpo-color-3d",[
 S("underwater",[A("diver",-0.5,3,"point"),E("🐙",0.8,1,3.8,0.8,float=True)],"Este animal cambia de color en un instante… y aun así se cree que no ve los colores.",label="El océano"),
 S("underwater",[A("diver",-0.5,3,"shock"),E("🐙",0.8,1,3.8,0.8,float=True)],"El pulpo tiene en la piel miles de bolsitas de color que puede abrir y cerrar en menos de un segundo.",shot="orbit",icons=["🐙","🎨","⚡"],icons_at=0.4),
 S("lab",[A("scientist",-0.4,3,"think")],"Pero sus ojos tienen un solo tipo de receptor de luz. Por eso se cree que ve casi sin colores.",shot="push",big=big("¿DALTÓNICO?","quizás",0.45,0.5)),
 S("lab",[A("scientist",-0.4,3,"point")],"Los científicos tienen ideas: algunos estudios sugieren que su piel podría detectar la luz por sí misma.",shot="crane"),
 S("underwater",[A("diver",-0.5,3,"cheer"),E("🐙",0.8,1,3.8,0.8,float=True)],"Sea como sea, se camufla tan bien que puede volverse casi invisible sobre las rocas.",shot="pan"),
 S("beach",[A("kid",-0.4,3,"shrug")],"¿Lo sabías? Dímelo en los comentarios.",dress=False),
],pub("Cambia de color pero NO los ve? 🐙🎨 #shorts","El pulpo cambia de color en un instante aunque sus ojos tendrían un solo tipo de receptor de luz.\n\n#shorts #animales #oceano","pulpo,colores,camuflaje,animales,datos curiosos,shorts",["CAMBIA","DE COLOR"],"COLOR",1))

write("226-elefante-saltar-3d",[
 S("field",[A("ranger",-0.5,3,"point"),E("🐘",1,1.2,4.6,1.5)],"Este gigante no puede saltar.",label="Sabana africana",dress=False),
 S("field",[A("ranger",-0.5,3,"think"),E("🐘",1,1.2,4.6,1.5)],"Un elefante adulto puede pesar más de seis toneladas. Y nunca despega las cuatro patas del suelo al mismo tiempo.",shot="orbit",dress=False,big=big("+6 T","de peso",0.45,0.55)),
 S("lab",[A("scientist",-0.4,3,"point")],"Sus huesos de las patas están hechos para aguantar peso, como columnas, no para impulsarse.",shot="push",icons=["🦴","🏛️","⬆️"],icons_at=0.4),
 S("field",[A("ranger",-0.5,3,"shock"),E("🐘",1,1.2,4.6,1.5)],"Pero no es lento: caminando rápido puede llegar a unos veinticinco kilómetros por hora.",shot="crane",dress=False),
 S("field",[A("ranger",-0.5,3,"cheer"),E("🐘",1,1.2,4.6,1.5)],"Y no le hace falta saltar: con esa trompa alcanza lo que quiera.",shot="pan",dress=False),
 S("field",[A("kid",-0.4,3,"shrug")],"¿Lo sabías? Dímelo en los comentarios.",dress=False),
],pub("El animal que NO puede saltar 🐘 #shorts","Los elefantes no pueden saltar: sus patas están hechas para soportar su enorme peso.\n\n#shorts #animales #elefantes","elefante,saltar,animales,africa,datos curiosos,shorts",["NO PUEDE","SALTAR"],"SALTAR",1))

write("227-coliseo-toldo-3d",[
 S("city",[A("soldier",-0.4,3,"point")],"El Coliseo de Roma tenía techo… y se podía abrir y cerrar.",label="Roma, hace ~2000 años",cars=False),
 S("city",[A("soldier",-0.4,3,"think")],"Se llamaba velario: un enorme toldo de tela que cubría las gradas para dar sombra.",shot="orbit",cars=False,icons=["☀️","⛱️","🏟️"],icons_at=0.4),
 S("city",[A("sailor",-0.4,3,"carry")],"Para moverlo usaban cuerdas y postes. Según se cuenta, lo manejaban marineros, expertos en velas.",shot="push",cars=False,big=big("TECHO","retráctil",0.45,0.55)),
 S("city",[A("noble",-0.4,3,"cheer")],"Cabían unas cincuenta mil personas. Sin sombra, el sol de verano habría sido insoportable.",shot="crane",cars=False),
 S("city",[A("scientist",-0.4,3,"point")],"Todavía se ven, en lo alto del muro, las piedras donde se sostenían los postes.",shot="pan",cars=False),
 S("city",[A("kid",-0.4,3,"shrug")],"¿Lo sabías? Dímelo en los comentarios.",cars=False),
],pub("El Coliseo tenía TECHO 🏟️ #shorts","El Coliseo romano tenía un enorme toldo, el velario, que daba sombra a los espectadores.\n\n#shorts #historia #roma","coliseo,roma,velario,historia,datos curiosos,shorts",["TENÍA","TECHO"],"TECHO",2))

write("228-cacahuate-3d",[
 S("room",[A("kid",-0.5,3,"point"),E("🥜",0.7,1.1,3.6,0.5)],"El cacahuate no es una nuez.",label="Tu botana"),
 S("lab",[A("scientist",-0.4,3,"point"),E("🥜",0.7,1.1,3.6,0.5)],"Es una legumbre: pariente de los frijoles, las lentejas y los chícharos.",shot="orbit",icons=["🥜","🫘","🌱"],icons_at=0.4),
 S("field",[A("farmer",-0.4,3,"shock")],"Y crece de una forma rarísima: la flor se agacha y mete su tallo bajo tierra. Ahí se forma el cacahuate.",shot="push",big=big("BAJO","tierra",0.45,0.55)),
 S("field",[A("farmer",-0.4,3,"think")],"Por eso hay que sacarlo de la tierra, como una papa, para cosecharlo.",shot="crane"),
 S("field",[A("farmer",-0.4,3,"cheer")],"Y la palabra «cacahuate» viene del náhuatl. Se cultiva en América desde hace miles de años.",shot="pan"),
 S("room",[A("kid",-0.4,3,"shrug")],"¿Con chile o natural? Dímelo en los comentarios."),
],pub("El cacahuate NO es una nuez 🥜 #shorts","El cacahuate es una legumbre, pariente del frijol, y crece bajo tierra.\n\n#shorts #comida #ciencia","cacahuate,legumbre,comida,ciencia,datos curiosos,shorts",["NO ES","NUEZ"],"NUEZ",2))

write("229-libertad-verde-3d",[
 S("city",[A("man",-0.4,3,"point"),E("🗽",1.4,2,6,1.6,keep_emoji=True)],"La Estatua de la Libertad no siempre fue verde.",label="Nueva York"),
 S("city",[A("man",-0.4,3,"think"),E("🗽",1.4,2,6,1.6,keep_emoji=True)],"Cuando se inauguró en mil ochocientos ochenta y seis, era color café brillante, como una moneda nueva.",shot="orbit",big=big("1886","color cobre",0.45,0.55)),
 S("lab",[A("scientist",-0.4,3,"point")],"Está cubierta de cobre. Y el cobre, con el aire, la lluvia y la sal del mar, cambia de color con los años.",shot="push",icons=["🟤","🌧️","🟢"],icons_at=0.4),
 S("lab",[A("scientist",-0.4,3,"think")],"Se forma una capa verde llamada pátina. En unos treinta años la estatua quedó verde.",shot="crane"),
 S("city",[A("man",-0.4,3,"cheer"),E("🗽",1.4,2,6,1.6,keep_emoji=True)],"Y esa capa la protege: evita que el cobre de abajo se siga dañando.",shot="pan"),
 S("city",[A("kid",-0.4,3,"shrug")],"¿Lo sabías? Dímelo en los comentarios."),
],pub("La Estatua de la Libertad era CAFÉ 🗽 #shorts","La estatua está hecha de cobre; con los años se formó una pátina verde que la protege.\n\n#shorts #historia #ciencia","estatua de la libertad,cobre,patina,historia,datos curiosos,shorts",["NO ERA","VERDE"],"VERDE",1))

write("230-perezoso-digiere-3d",[
 S("forest",[A("ranger",-0.5,3,"point"),E("🦥",0.9,1.8,4,0.8)],"Este animal tarda semanas en digerir una comida.",label="Selva de Centroamérica",dress=False),
 S("forest",[A("ranger",-0.5,3,"think"),E("🦥",0.9,1.8,4,0.8)],"Los perezosos comen hojas, que dan muy poca energía.",shot="orbit",dress=False,icons=["🍃","🔋","🐌"],icons_at=0.4),
 S("lab",[A("scientist",-0.4,3,"shock")],"Su digestión es lentísima. Algunos estudios dicen que una comida puede tardar semanas en recorrer su cuerpo.",shot="push",big=big("SEMANAS","para digerir",0.45,0.5)),
 S("forest",[A("ranger",-0.5,3,"point"),E("🦥",0.9,1.8,4,0.8)],"Para ahorrar energía se mueven poco y despacito. Y bajan del árbol más o menos una vez por semana para ir al baño.",shot="crane",dress=False),
 S("forest",[A("ranger",-0.5,3,"cheer"),E("🦥",0.9,1.8,4,0.8)],"En su pelo pueden crecer algas, que lo ayudan a camuflarse de verde.",shot="pan",dress=False),
 S("forest",[A("kid",-0.4,3,"shrug")],"¿Lo sabías? Dímelo en los comentarios.",dress=False),
],pub("Tarda SEMANAS en digerir 🦥 #shorts","Los perezosos digieren tan lento que una comida puede tardar semanas en su cuerpo.\n\n#shorts #animales #selva","perezoso,digestion,animales,selva,datos curiosos,shorts",["SEMANAS","DIGIRIENDO"],"SEMANAS",2))

write("231-jirafa-cuello-3d",[
 S("field",[A("ranger",-0.5,3,"point"),E("🦒",0.8,1.6,4.2,1.3)],"Tu cuello y el de una jirafa tienen algo en común.",label="Sabana africana",dress=False),
 S("field",[A("ranger",-0.5,3,"think"),E("🦒",0.8,1.6,4.2,1.3)],"El cuello de una jirafa puede medir casi dos metros.",shot="orbit",dress=False,big=big("~2 M","de cuello",0.45,0.55)),
 S("lab",[A("scientist",-0.4,3,"shock")],"Y sin embargo, tiene siete vértebras. Exactamente las mismas que tú.",shot="push",big=big("7","vértebras",0.45,0.6)),
 S("lab",[A("scientist",-0.4,3,"point")],"La diferencia es el tamaño: cada vértebra de la jirafa puede medir más de veinticinco centímetros.",shot="crane",icons=["🦴","📏","🦒"],icons_at=0.4),
 S("field",[A("ranger",-0.5,3,"cheer"),E("🦒",0.8,1.6,4.2,1.3)],"Casi todos los mamíferos tienen siete vértebras en el cuello, hasta los ratones.",shot="pan",dress=False),
 S("field",[A("kid",-0.4,3,"shrug")],"¿Lo sabías? Dímelo en los comentarios.",dress=False),
],pub("Tu cuello = el de una JIRAFA? 🦒 #shorts","La jirafa tiene 7 vértebras en el cuello, igual que los humanos; solo son mucho más grandes.\n\n#shorts #animales #cuerpohumano","jirafa,cuello,vertebras,animales,datos curiosos,shorts",["7","VÉRTEBRAS"],"7",2))

write("232-chimborazo-3d",[
 S("snow",[A("ranger",-0.5,3,"point"),P("mountain",2.6,18,scale=1.4)],"El punto más cercano a las estrellas no es el Everest.",label="Ecuador",dress=False),
 S("lab",[A("scientist",-0.4,3,"think")],"La Tierra no es una bola perfecta: es un poco más ancha en el ecuador, como si estuviera algo aplastada.",shot="orbit",icons=["🌍","↔️","⚪"],icons_at=0.4),
 S("snow",[A("ranger",-0.5,3,"shock"),P("mountain",2.6,18,scale=1.4)],"Por eso el volcán Chimborazo, en Ecuador, es el punto de la superficie más alejado del centro de la Tierra.",shot="push",dress=False,big=big("CHIMBORAZO","6,263 m",0.45,0.45)),
 S("snow",[A("scientist",-0.4,3,"point")],"Medido desde el nivel del mar, el Everest es más alto. Pero medido desde el centro del planeta, gana el Chimborazo por unos dos kilómetros.",shot="crane",dress=False),
 S("snow",[A("ranger",-0.5,3,"cheer"),P("mountain",2.6,18,scale=1.4)],"Así que su cima es el lugar donde estás más cerca del espacio.",shot="pan",dress=False),
 S("snow",[A("kid",-0.4,3,"shrug")],"¿Lo sabías? Dímelo en los comentarios.",dress=False),
],pub("Más cerca del espacio que el EVEREST 🏔️🇪🇨 #shorts","El Chimborazo, en Ecuador, es el punto de la superficie más alejado del centro de la Tierra.\n\n#shorts #geografia #ecuador","chimborazo,everest,ecuador,geografia,datos curiosos,shorts",["MÁS QUE EL","EVEREST"],"EVEREST",2))

write("233-venus-caliente-3d",[
 S("space",[A("astronaut",-0.5,3,"point")],"El planeta más caliente no es el más cercano al Sol.",label="Sistema solar"),
 S("space",[A("astronaut",-0.5,3,"think")],"Mercurio es el más cercano. Pero el más caliente es Venus, el segundo.",shot="orbit",icons=["☀️","☿️","♀️"],icons_at=0.4),
 S("desert",[A("astronaut",-0.5,3,"shock")],"En Venus la temperatura ronda los cuatrocientos sesenta grados. Suficiente para derretir el plomo.",shot="push",dress=False,big=big("~460 °C","en Venus",0.45,0.55)),
 S("lab",[A("scientist",-0.4,3,"point")],"¿Por qué? Su atmósfera es muy gruesa y está llena de dióxido de carbono. Atrapa el calor como una cobija.",shot="crane"),
 S("lab",[A("scientist",-0.4,3,"think")],"Mercurio casi no tiene atmósfera: de día se calienta muchísimo, pero de noche se congela.",shot="pan"),
 S("space",[A("kid",-0.4,3,"shrug")],"¿Lo sabías? Dímelo en los comentarios."),
],pub("El planeta MÁS CALIENTE no es Mercurio 🔥🪐 #shorts","Venus llega a unos 460 °C por su atmósfera gruesa de dióxido de carbono.\n\n#shorts #espacio #planetas","venus,mercurio,planetas,espacio,datos curiosos,shorts",["MÁS","CALIENTE"],"CALIENTE",2))
