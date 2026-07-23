"""
server deployment, execution, and serving module
this module serves as the project entry point for running the development server

for production, use hypercorn directly via the terminal:
    hypercorn coglex:application --bind 0.0.0.0:5000
"""


# importing application object to run
from coglex import application

# importing global config parameters
import config

# importing generic helper utilities
from utils import sprint


# application entry point
if __name__ == "__main__":
    try:
        # serving development server (quart's built-in dev runner, backed by hypercorn)
        application.run(host=config.SERVER_HOST, port=config.SERVER_PORT, debug=config.SERVER_DEBUG)
    except Exception as ex:
        # printing failures
        sprint("RED", str(ex))
