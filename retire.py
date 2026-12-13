"""Dry run by default. Never remove the workspace, shared images, Ollama or unrelated workflows."""
import argparse, subprocess, os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PROJECT="agentops-lab"
DBS=(".local/lab.sqlite",".local/evaluation.sqlite",".local/replay.sqlite",".local/stack/lab.sqlite")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true",help="run the displayed plan")
    parser.add_argument("--volumes",action="store_true",help="remove the dedicated n8n and Qdrant volumes")
    parser.add_argument("--tickets",action="store_true",help="remove only the demo SQLite databases and their journals")
    parser.add_argument("--local",action="store_true",help="skip Docker entirely, only handle the non-Compose databases")
    args=parser.parse_args()
    if args.local and args.volumes:
        parser.error("--local cannot use --volumes")
    os.chdir(ROOT)
    cmd=["docker","compose","-p",PROJECT,"-f","compose.yaml","down"]
    if args.volumes:
        cmd.append("--volumes")
    print("AgentOps Lab |", "APLICAR" if args.apply else "VISTA PREVIA")
    print("Detén antes el servidor local con Ctrl+C. La ruta local se omite.")
    if not args.local:
        print("Servicios del proyecto: api, qdrant, n8n. Redes: agentops-lab_default, agentops-lab_private")
        print("Volúmenes agentops-lab_index, agentops-lab_automation:", "ELIMINAR" if args.volumes else "conservar")
        print("Comando:",subprocess.list2cmdline(cmd))
        for kind in ("container","volume","network"):
            try:
                p=subprocess.run(["docker",kind,"ls",*(["-a"] if kind=="container" else []),
                      "--filter","label=com.docker.compose.project="+PROJECT,
                      "--format","{{.Names}}" if kind=="container" else "{{.Name}}"],text=True,capture_output=True)
            except OSError:
                print(kind,"Docker no disponible")
                continue
            print(kind,p.stdout.strip() or ("sin acceso" if p.returncode else "ninguno"))
    targets=[]
    for base in (DBS[:-1] if args.local else DBS):
        for suffix in ("","-shm","-wal","-journal"):
            path=ROOT/(base+suffix)
            if path.resolve()!=path or not path.resolve().is_relative_to(ROOT):
                raise SystemExit("Ruta redirigida. Se cancela la operación.")
            if path.is_file():
                targets.append(path)
                print("ELIMINAR" if args.tickets else "Conservar",path.relative_to(ROOT))
    print("Se conservan código, corpus, evidencias, modelos, imágenes y cualquier n8n ajeno.")
    if not args.apply:
        print("Vista previa sin cambios. Añade --apply para ejecutar.")
        return
    if not args.local:
        subprocess.run(cmd,check=True)
    if args.tickets:
        for path in targets:
            path.unlink()

if __name__=="__main__":
    main()
