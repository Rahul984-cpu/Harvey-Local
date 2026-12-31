"""Start the bundled Harvey extension using its original command registry."""
import argparse
import sys
from pathlib import Path
from harvey_extension import install

def main():
    sys.path.insert(0,str(Path(__file__).resolve().parent/"upstream-source"))
    from sellbird.extensions import Registry
    commands=Registry()
    install(commands)
    help_text, configure = commands.cli_commands["local-desk"]
    parser=argparse.ArgumentParser(description=help_text)
    launch=configure(parser)
    launch(parser.parse_args())

if __name__=="__main__":
    main()
