# Distributed Service Nodes

Proiect pentru disciplina **Rețele de Calculatoare**. Aplicația implementează o rețea de noduri interconectate, unde fiecare nod funcționează simultan ca **server** și **client**.

## Tehnologii folosite

- Python 3
- TCP sockets
- JSON pentru comunicarea dintre noduri
- Servicii simulate
- Interfață în consolă
- Visual Studio Code

## Descriere

Fiecare nod:

- pornește un server TCP local;
- citește o listă de noduri vecine dintr-un fișier de configurare;
- încearcă să se conecteze automat la primul vecin disponibil;
- menține o singură conexiune activă către un alt nod;
- expune o listă de servicii locale;
- permite listarea, pornirea, oprirea și verificarea stării serviciilor;
- detectează pierderea conexiunii și încearcă reconectarea la alt nod disponibil.

Serviciile sunt simulate. Aplicația nu pornește procese reale, ci modifică intern starea serviciilor între `running` și `stopped`.

## Structura proiectului

```text
distributed-service-nodes/
├── configs/
│   ├── node-a.json
│   ├── node-b.json
│   ├── node-c.json
│   ├── services-a.json
│   ├── services-b.json
│   └── services-c.json
├── src/
|   ├── __init__.py
│   ├── client.py
│   ├── main.py
│   ├── node.py
│   ├── protocol.py
│   ├── server.py
│   └── service_manager.py
├── .gitignore
├── README.md
├── start.bat
├── stop.bat
```

## Rulare

Comenzile se rulează din folderul principal al proiectului.

### Terminal 1 - node-c

```bash
python -m src.main --node-config configs/node-c.json --services-config configs/services-c.json
```

### Terminal 2 - node-b

```bash
python -m src.main --node-config configs/node-b.json --services-config configs/services-b.json
```

### Terminal 3 - node-a

```bash
python -m src.main --node-config configs/node-a.json --services-config configs/services-a.json
```

Ordinea recomandată de pornire este: `node-c`, `node-b`, `node-a`.

## Comenzi disponibile

```text
help
peers
connected
local services
local status <nume-serviciu>
local start <nume-serviciu>
local stop <nume-serviciu>
remote services
remote status <nume-serviciu>
remote start <nume-serviciu>
remote stop <nume-serviciu>
exit
```

## Scenariu demo

După pornirea celor trei noduri, în terminalul lui `node-a` se pot rula:

```text
connected
peers
remote services
remote status auth-service
remote start auth-service
remote status auth-service
remote stop auth-service
remote status auth-service
```

Pentru testarea reconectării:

1. se oprește `node-b` cu `Ctrl+C`;
2. `node-a` detectează pierderea conexiunii;
3. `node-a` încearcă reconectarea la următorul vecin disponibil;
4. se verifică noua conexiune cu:

```text
connected
remote services
```

Dacă `node-c` este disponibil, `node-a` se va reconecta la acesta.

## Funcționalități implementate

- conectare automată la un nod din lista de proximitate;
- nod hibrid: server și client în același timp;
- comunicare TCP folosind mesaje JSON;
- listarea serviciilor locale și remote;
- interogarea stării unui serviciu;
- pornirea și oprirea serviciilor simulate;
- confirmarea rezultatului execuției;
- tratarea comenzilor invalide;
- tratarea serviciilor inexistente;
- detectarea deconectării;
- reconectarea automată la alt nod disponibil.
