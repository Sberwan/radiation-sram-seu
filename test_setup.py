import sys
import numpy
import scipy
import matplotlib
import pandas
import subprocess

print("Python:", sys.version)
print("Interpreter:", sys.executable)

print("NumPy:", numpy.__version__)
print("SciPy:", scipy.__version__)
print("Matplotlib:", matplotlib.__version__)
print("Pandas:", pandas.__version__)

subprocess.run(["ngspice_con", "--version"], check=True)

print("\nRESEARCH ENVIRONMENT READY!")