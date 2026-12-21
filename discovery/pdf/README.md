# PDF del Discovery

[discovery.md](../discovery.md) es la fuente editable. Esta carpeta reúne la [copia aprobada](PRODE-discovery-aprobado.pdf), los scripts para regenerarla y el [informe de comprobaciones de la revisión 5](previews/revision-5/qa-report.json).

El informe registra la revisión, la cantidad de páginas y enlaces, las comprobaciones de contenido contra el Markdown y cualquier problema detectado. También indica si se hizo una revisión visual. Las imágenes de previsualización y el texto extraído se generan localmente.

Para actualizar el PDF y verificarlo, ejecutá desde la raíz del repositorio con Python, ReportLab, pypdf, pdfplumber y Pillow. El generador usa las fuentes Arial de Windows.

```powershell
python discovery/pdf/generate_discovery_pdf.py
python discovery/pdf/qa_discovery_pdf.py
```

El primer comando actualiza la copia aprobada. Para generar un borrador en otra ruta, pasá `--output` al generador.
