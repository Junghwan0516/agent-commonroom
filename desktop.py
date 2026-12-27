"""Desktop entry point. The server stays visible in a console for logs and Ctrl+C."""
import sys
from server import main

if __name__=='__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--evidence':
        sys.argv.pop(1)
        from evidence import main as evidence_main
        raise SystemExit(evidence_main())
    if '--no-browser' in sys.argv:
        sys.argv.remove('--no-browser')
    elif '--help' not in sys.argv:
        sys.argv.append('--open-browser')
    main()
