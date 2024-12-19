#!/usr/bin/env python2

import os
import sys
import numpy as np
import copy

from cemrg_heartbuilder.modeling.process_handler import correct_fibres
from cemrg_heartbuilder.common.config import configure_logging
milog = configure_logging(log_name=__name__)

def main(mshName) :
	correct_fibres(mshName)

if __name__ == '__main__':
	main(sys.argv[1])