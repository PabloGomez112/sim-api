from http.server import BaseHTTPRequestHandler
from endpoint_entity import EndpointEntity
from typing import List

class RequestHandler(BaseHTTPRequestHandler):
    def __init__(self, request, client_address, server) -> None:
        super().__init__(request, client_address, server)
        
        self.endpoints: List[EndpointEntity] = list()


    def add_endpoint(self, name: str):
        new_endpoint = EndpointEntity(name)
        self.endpoints.append(new_endpoint)

    def remove_endpoint(self, name: str):
        for i in range(len(self.endpoints) - 1):
            if name == self.endpoints[i].get_name():
                self.endpoints.pop(i)
                break

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write("<html><title>SIM-API</title><body><h1>Hello World!</h1></body></html>".encode("utf-8"))
