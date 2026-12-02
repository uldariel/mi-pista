# Mi pista

App web instalable (PWA) para practicar pasos de salsa y bachata con clips de vídeo de clase.

- Pestañas de salsa y bachata, buscador y clips agrupados por paso.
- Secuencias: varios pasos seguidos.
- Editor para añadir vídeos, marcar trozos y ponerles nombre. Se guardan en el móvil y se sincronizan con un repositorio privado de GitHub.
- Recibe vídeos compartidos desde otras apps de Android.
- Funciona sin conexión.

Publicada con GitHub Pages. Para instalarla, abre la dirección en Chrome en Android y elige "Instalar app".
Más detalles en `LEEME.txt`.

## Tests

Pruebas automáticas que abren la app en Chromium (Playwright) y la usan como una persona:
marcar trozos, buscador, secuencias, copia de seguridad, vídeos compartidos,
sincronización con GitHub (simulada, con dos dispositivos) y la vista de móvil.

```bash
pip install -r tests/requirements.txt
python -m playwright install chromium
python -m pytest tests
```

No hace falta servidor ni conexión: la app se sirve desde la carpeta y GitHub se simula.
Se ejecutan solas en GitHub Actions con cada cambio (pestaña **Actions** del repositorio).
