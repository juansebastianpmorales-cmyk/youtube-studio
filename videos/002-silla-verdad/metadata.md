# La silla de la verdad (Short, 5 s, 1080x1920, 30 fps)
Voz: "En este pueblo, si mientes en esta silla, sales volando. Yo dije: ¡nunca miento!"

    python3 voice.py MODELO.onnx                                      # dentro de DIR_VOZ
    python3 audio.py DIR_VOZ mix.wav
    python3 scene.py EXR_DIR --scale 67 --spp 10 --font Montserrat.ttf   # pip install bpy OpenEXR
    python3 post.py EXR_DIR mix.wav salida.mp4 Montserrat.ttf

Todo es procedural: decorado, personajes, música y efectos son originales.
