import argparse
import pathlib
import sys

from make_output import make_graph_file
from parse_swagger import parse_file, make_graph


def parse_var(s):
    """
    Parse a key, value pair, separated by '='
    That's the reverse of ShellArgs.

    On the command line (argparse) a declaration will typically look like:
        foo=hello
    or
        foo="hello world"
    """
    items = s.split('=')
    value = None
    key = items[0].strip() # we remove blanks around keys, as is logical
    if len(items) > 1:
        # rejoin the rest:
        value = '='.join(items[1:])
    return key, value

def parse_vars(items):
    """
    Parse a series of key-value pairs and return a dictionary
    """
    d = {}

    if items:
        for item in items:
            key, value = parse_var(item)
            if key in ("only_2xx", "short_non_2xx", "skip_content_type_level"):
                if value in ('true', "True", "false", "False"):
                    value = bool(value)
                else:
                    print(f"Incorrect value '{value}' for boolean key '{key}'")
                    sys.exit(1)
            d[key] = value
    return d


if '__main__' == __name__:
    parser = argparse.ArgumentParser(formatter_class=argparse.RawTextHelpFormatter)

    parser.add_argument(
        "swagger", type=str, help="Path to input swagger.yaml"
    )
    parser.add_argument(
        "output_path", type=str, help="Path to output folder"
    )
    parser.add_argument(
        "--format", type=str, help="Output file type", choices=['png', 'pdf'], default='png'
    )
    parser.add_argument(
        "--options", type=str, help="""key=value pairs with additional parameters.
- only_2xx - add in graph only HTTP 2xx responses, true/false
- short_non_2xx - if presented, for non-2xx HTTP responses add only short description, true/false
- skip_content_type_level - dont add content type level to graph, true/false
- font_name - name of preferred font for output graph. must be string surrounded by double quotes""",
        metavar="KEY=VALUE",
        nargs='+'
    )
    args = parser.parse_args()
    values = parse_vars(args.options)

    swagger_file = pathlib.Path(args.swagger)
    if not swagger_file.exists():
        print(f"Error: File '{args.swagger}' not found.", file=sys.stderr)
        sys.exit(1)

    path = pathlib.Path(args.output_path)
    if "~" in args.output_path:
        path = path.expanduser()
    if not path.exists():
        print(f"Error. Folder '{args.output_path}' not found.", file=sys.stderr)
        sys.exit(1)

    # Вызов функции конвертации
    file = parse_file(args.swagger)
    gr = make_graph(file,
                    only_2xx=values.get("only_2xx", False),
                    short_non_2xx=values.get("short_non_2xx", False),
                    skip_content_type_level=values.get("skip_content_type_level", False)
                    )
    make_graph_file(gr,
                    path=path,
                    # filename=args.filename,
                    format=args.format,
                    font_name=values.get("font_name", None)
                    )
