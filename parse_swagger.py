from dataclasses import dataclass

import sys
import yaml

@dataclass
class Nodes:
    # class-wrapper around of the set() for catching None values
    nodes = set()

    def add(self, value):
        if value is None:
            raise ValueError
        self.nodes.add(value)

    def __iter__(self):
        return self.nodes.__iter__()

@dataclass
class OpenAPIGraph:
    nodes = Nodes()
    edges = dict() # of sets
    info = dict()

    @staticmethod
    def get_method_node_id(method, path):
        return f"{method.lower()}_{path.lower()}"

    def add_method(self, path, method):
        node_id = self.get_method_node_id(method, path)
        self.nodes.add(node_id)
        self.info[node_id] = {"type": "method", "label": f"{method.upper()} {path}"}
        return node_id

    def add_schema(self, name, orphaned=False):
        self.nodes.add(name)
        if orphaned:
            self.info[name] = {"type": "orphaned", "label": name}
        else:
            self.info[name] = {"type": "schema", "label": name}

    def add_response(self, name):
        self.nodes.add(name)
        self.info[name] = {"type": "response", "label": name}

    def add_body_node(self, method, path):
        node_id = self.get_method_node_id(method, path) + "_body"
        self.nodes.add(node_id)
        self.info[node_id] = {"type": "resp_code", "label": "body"}
        return node_id

    def add_content_type(self, ct, method, path, resp_code = None):
        if resp_code is not None:
            node_id = self.get_method_node_id(method, path) + "_" + resp_code + "_" + ct
        else:
            node_id = self.get_method_node_id(method, path) + "_" + ct
        self.nodes.add(node_id)
        self.info[node_id] = {"type": "content_type", "label": ct}
        return node_id

    def add_response_code(self, code, method, path):
        node_id = self.get_method_node_id(method, path) + "_" + code
        self.nodes.add(node_id)
        self.info[node_id] = {"type": "resp_code", "label": code}
        return node_id

    def add_request_body(self, method, path):
        node_id = self.get_method_node_id(method, path) + "_req_body"
        self.nodes.add(node_id)
        self.info[node_id] = {"type": "request_body", "label": "Req"}
        return node_id

    def add_request(self, name):
        self.nodes.add(name)
        self.info[name] = {"type": "request", "label": name}

    def add_edge(self, start_node, end_node):
        if start_node not in self.edges.keys():
            self.edges[start_node] = {end_node}
        else:
            self.edges[start_node].add(end_node)


def get_content(node: dict):
    ct_schemas = {}
    for content_type in node['content'].keys():
        for cp in node['content'][content_type].keys():
            if cp == 'schema':
                if node['content'][content_type]['schema'].get('$ref') is not None:
                    ct_schemas[content_type] = node['content'][content_type]['schema']['$ref'].split('/')[-1]
                else:
                    ct_schemas[content_type] = None
    return ct_schemas

def parse_file(file):
    with open(file, mode='r', encoding='utf-8') as stream:
        try:
            # workaround to tab as separator
            stream = stream.read().replace("\t", " ")
            return yaml.safe_load(stream)
        except yaml.YAMLError as exc:
            print(exc)
            sys.exit(1)

def iter_schema(schemas: dict, schema_name, gr_obj: OpenAPIGraph):
    if schemas[schema_name].get("properties", None) is None:
        if schemas[schema_name].get("$ref", None) is not None:
            inner_schema_name = schemas[schema_name]['$ref'].split('/')[-1]
            gr_obj.add_schema(inner_schema_name)
            gr_obj.add_edge(start_node=schema_name, end_node=inner_schema_name)
            iter_schema(schemas, inner_schema_name, gr_obj)
        else:
            gr_obj.add_schema(schema_name)
    else:
        for prop in schemas[schema_name]['properties']:
            if schemas[schema_name]['properties'][prop].get("$ref") is not None:
                inner_schema_name = schemas[schema_name]['properties'][prop].get("$ref").split('/')[-1]
                gr_obj.add_schema(inner_schema_name)
                gr_obj.add_edge(start_node=schema_name, end_node=inner_schema_name)
                iter_schema(schemas, inner_schema_name, gr_obj)
            if schemas[schema_name]['properties'][prop].get("items") is not None:
                if schemas[schema_name]['properties'][prop]['items'].get("$ref") is not None:
                    inner_schema_name = schemas[schema_name]['properties'][prop]['items'].get("$ref").split('/')[-1]
                    gr_obj.add_schema(inner_schema_name)
                    gr_obj.add_edge(start_node=schema_name, end_node=inner_schema_name)
                    iter_schema(schemas, inner_schema_name, gr_obj)

def make_graph(swg: dict, **kwargs):
    gr = OpenAPIGraph()
    for path in swg['paths'].keys():
        for method in swg['paths'][path].keys():
            method_node_id = gr.add_method(method=method, path=path)
            if swg['paths'][path][method].get('requestBody') is not None:
                gt = get_content(swg['paths'][path][method]['requestBody'])
                bd_id = gr.add_request_body(method=method, path=path)
                gr.add_edge(start_node=method_node_id, end_node=bd_id)
                for s in gt.keys():
                    if gt[s] is None:
                        if kwargs.get('skip_content_type_level', False) is False:
                            ct_node_id = gr.add_content_type(ct=s, method=method, path=path)
                            gr.add_edge(
                                start_node=bd_id,
                                end_node=ct_node_id)
                        continue
                    gr.add_request(gt[s])
                    if kwargs.get('skip_content_type_level', False) is False:
                        ct_node_id = gr.add_content_type(ct=s, method=method, path=path)
                        gr.add_edge(
                            start_node=bd_id,
                            end_node=ct_node_id)
                        gr.add_edge(start_node=ct_node_id,
                                    end_node=gt[s])
                    else:
                        gr.add_edge(start_node=bd_id,
                                    end_node=gt[s])
                    iter_schema(schemas=swg['components']['schemas'], schema_name=gt[s], gr_obj=gr)
            if swg['paths'][path][method].get('responses') is not None:
                for response in swg['paths'][path][method]['responses'].keys():
                    if kwargs.get('only_2xx', False) is True:  # output only HTTP 2xx and body
                        if not response.startswith("2"):
                            continue
                    code_node_id = gr.add_response_code(code=response, method=method, path=path)
                    # add method + response_code
                    gr.add_edge(start_node=method_node_id,
                                end_node=code_node_id)
                    if kwargs.get('short_non_2xx', False) is True:  # short information for non 2xx HTTP
                        if not response.startswith("2"):
                            continue
                    if swg['paths'][path][method]['responses'][response].get('content', None) is None:
                        if response == "200":
                            print(f'{method.upper()} {path}: {response} has empty body')
                        # responses like 201/204 are without body
                        continue
                    gt = get_content(swg['paths'][path][method]['responses'][response])
                    for s in gt.keys():
                        if gt[s] is None:
                            # warning about report with empty schema
                            print(f'{method.upper()} {path}: {response} has empty schema declaration')
                            continue
                        gr.add_response(gt[s])
                        if kwargs.get('skip_content_type_level', False) is False:
                            ct_node_id = gr.add_content_type(ct=s, method=method, path=path, resp_code=response)
                            # add response_code + content_type
                            gr.add_edge(start_node=code_node_id,
                                        end_node=ct_node_id)
                            # add content_type + response
                            gr.add_edge(start_node=ct_node_id,
                                        end_node=gt[s])
                        else:
                            # add resp_code + response
                            gr.add_edge(start_node=code_node_id,
                                        end_node=gt[s])
                        iter_schema(schemas = swg['components']['schemas'], schema_name=gt[s], gr_obj=gr)
    # seek for orphaned schemas
    for schema in swg['components']['schemas'].keys():
        if schema not in gr.nodes:
            gr.add_schema(name=schema, orphaned=True)
    return gr