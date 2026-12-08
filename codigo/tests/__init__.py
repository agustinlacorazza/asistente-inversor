"""Las pruebas usan carpetas temporales: nunca leen ni escriben los datos del usuario."""

import atexit
import os
import shutil
import tempfile

# Tiene que quedar definido antes de que se importe `inversor.comun`.
_CARPETA = tempfile.mkdtemp(prefix="inversor-pruebas-")
os.environ["INVERSOR_DATOS"] = os.path.join(_CARPETA, "datos")
os.environ["INVERSOR_INFORMES"] = os.path.join(_CARPETA, "informes")
atexit.register(shutil.rmtree, _CARPETA, ignore_errors=True)
