"""One thread for numpy's linear algebra. Import this before numpy.

The arrays here are small. With a thread for each of 32 processors a square took as long as with one
(89 s) and more than twice the processor time (357 s, not 164), and its points differed in the last
bit from one thread count to the next. With one thread two builds give the same file, byte for byte.
OPENBLAS_NUM_THREADS in the environment still wins.
"""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
