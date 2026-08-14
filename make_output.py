import graphviz
import pathlib

from parse_swagger import OpenAPIGraph


def make_graph_file(gr: OpenAPIGraph, path, **kwargs):
    if kwargs.get('font_name') is None:
        font_name = "Comic Sans MS"
    else:
        font_name = kwargs['font_name']
    g = graphviz.Digraph('OpenAPI Graph', filename='out', format=kwargs['format'])
    g.engine = 'dot'
    g.graph_attr['rankdir'] = 'LR'
    g.attr(bgcolor='#fff1e6')
    g.attr('edge', color='#264653')
    for nd in gr.nodes:
        if nd in gr.info.keys():
            label = gr.info[nd]['label']
            tp = gr.info[nd]['type']
        else:
            label = None
            tp = None
        shape = None
        node_bg_color = 'white'
        color = 'black'
        font_color = 'black'
        style = 'filled'
        # palette - https://coolors.co/palette/e2e2df-d2d2cf-e2cfc4-f7d9c4-faedcb-c9e4de-c6def1-dbcdf0-f2c6de-f9c6c9
        if tp is not None:
            if tp == 'resp_code':
                shape = 'egg'
            elif tp == 'request_body':
                shape = 'egg'
                node_bg_color= '#FAEDCB'
            elif tp == 'method':
                label = f"<<B>{label}\n</B>>"
                shape = 'box'
                node_bg_color = '#F9C6C9'
                color = node_bg_color
                style='rounded,filled'
            elif tp == 'schema':
                node_bg_color = '#FFB703'
                color = node_bg_color
                style = 'filled'
                font_color = '#023047'
            elif tp == 'request':
                node_bg_color = '#C9E4DE'
                color = node_bg_color
                style = 'filled'
            elif tp == 'response':
                node_bg_color = '#DBCDF0'
                color = node_bg_color
                style = 'filled'
            elif tp == 'orphaned':
                node_bg_color = '#c1121f'
                color = node_bg_color
                style = 'filled'
                font_color = 'white'
        g.node(name=nd, label = label, shape=shape, color=color, fillcolor=node_bg_color, style=style,
               fontcolor=font_color,
               fontname=font_name
               )
    for node in gr.edges.keys():
        for ed in gr.edges[node]:
            g.edge(tail_name=node, head_name=ed)
    g.view(pathlib.Path(path, f"out"))