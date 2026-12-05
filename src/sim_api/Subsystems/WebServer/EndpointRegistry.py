from sim_api.Subsystems.WebServer.endpoint_entity import EndpointEntity
from sim_api.Utils.endpoint_types import EndpointType
from sim_api.Subsystems.WebServer.response_entity import Response
from typing import List

class EndpointRegistry:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.endpoints = list()
        return cls._instance
        

    def add_endpoint(self, name: str,  req_type: EndpointType, response: Response):
        """
        Agrega un endpoint a la lista de endpoints activos
        """
        print("AGREGANDO ENDPOINT")
        new_endpoint = EndpointEntity(name, req_type, response)
        self.endpoints.append(new_endpoint)

    def remove_endpoint(self, name: str):
        for i in range(len(self.endpoints)):
            if name == self.endpoints[i].get_name():
                self.endpoints.pop(i)
                break

    def get_endpoints(self):
        return self.endpoints
    
