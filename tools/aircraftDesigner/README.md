# Aircraft Designer

This tool mimics a conceptual aircraft design tool, also called an *initializer*. From a few
tool-specific parameters (wing area, aspect ratio, masses, flight state) it creates the CPACS
aircraft model that the analysis tools work on. It starts from the wing of the Pilatus P-3 (template
in `resources/`) and scales it to the requested wing area and aspect ratio. In a full aircraft
synthesis the analysis results would come back to this tool for re-sizing, but the tutorials stop
after one pass.

Unlike the other tools, it has no core without CPACS, because its job is CPACS itself. See
[docs/tools.md](../../docs/tools.md).
