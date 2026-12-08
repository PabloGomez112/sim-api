from sim_api import WebServer
from sim_api.Subsystems.WebServer.EndpointRegistry import EndpointRegistry
from sim_api.Subsystems.WebServer.response_entity import Response, ResponseJson
from sim_api.Utils.endpoint_types import EndpointType
import json

def main():
    endpoint_manager = EndpointRegistry()
    json_data = {"message":"Hello World!"}
    response_test = ResponseJson(json.dumps(json_data))
    endpoint_manager.add_endpoint("hello", EndpointType.GET, response_test)

    server = WebServer(7777)
    server.start_server()

