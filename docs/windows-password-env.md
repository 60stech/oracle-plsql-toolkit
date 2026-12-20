# Oracle `password_env` su Windows — Credential Manager, senza moduli esterni

Windows helper (v0.7.1): `scripts/Start-ClaudeOracle.ps1` uses Windows Credential Manager directly — no external PowerShell module to install, passwords never in files, chat, or on screen. Italian instructions below; the workflow is: profiles JSON outside Git with only `password_env` names, first run prompts hidden and stores targets `60sTech/<VARIABLE>`, later runs load session-only environment variables, launch Claude Code, and remove them on exit.

## Come funziona, in una frase

Nel JSON profili resta solo il **nome** della variabile (`password_env`);
lo script legge la password vera da Credential Manager, la mette in quella
variabile **solo per la sessione PowerShell e i suoi processi figli**
(Claude Code e il server MCP), e la rimuove quando Claude Code si chiude.

## Passo 1 — File profili fuori da Git (una volta)

Copia `templates/mcp-oracle-profiles.example.json` dal repo in
`C:\Users\<tuo-utente>\.oracle-profiles.json` e metti host/IP, porta,
servizio e utente reali per `dev` / `test` / `prod`.
Nel file **non** va nessuna password: solo `password_env`, per esempio
`"password_env": "ORACLE_DEV_RW_PASSWORD"`.

## Passo 2 — Prima esecuzione (salva le password)

Apri PowerShell nella cartella dello script ed esegui:

```powershell
powershell -ExecutionPolicy Bypass -File .\Start-ClaudeOracle.ps1
```

Per ogni `password_env` del JSON ti chiede la password una volta
(input nascosto) e la salva in Credential Manager con target
`60sTech/ORACLE_DEV_RW_PASSWORD` ecc. Puoi verificarle in
*Pannello di controllo → Gestione credenziali → Credenziali Windows*.
Poi lo script avvia Claude Code con le variabili già caricate.

## Passo 3 — Uso quotidiano

Stesso comando: nessuna richiesta, le password vengono lette da
Credential Manager e Claude Code parte pronto. All'agente dici come prima:
«Usa profilo dev, sola lettura» oppure «Prepara DML su test, dry-run e
rollback, non eseguire».

## Varianti utili

- Cambiare le password salvate: `.\Start-ClaudeOracle.ps1 -Update`
  (le richiede tutte e sovrascrive quelle in Credential Manager).
- Caricare le variabili senza avviare Claude, nella finestra corrente:
  `. .\Start-ClaudeOracle.ps1 -NoLaunch` poi `claude` a mano.
- Profili in un altro percorso:
  `.\Start-ClaudeOracle.ps1 -ProfilesFile "D:\config\oracle-profiles.json"`

## Caveat onesti

- Script preparato e riletto, **non provato sul tuo PC**: se PowerShell
  segnala un errore, mandami il testo dell'errore (non contiene password)
  e lo correggo.
- Le variabili d'ambiente sono visibili ai processi figli della sessione:
  è il meccanismo previsto da `password_env`, ma non avviare programmi
  non fidati dalla stessa finestra.
- `prod` resta sola lettura di default nel toolkit, indipendentemente
  dalle password caricate.
