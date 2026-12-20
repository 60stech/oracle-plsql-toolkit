<#
.SYNOPSIS
  Carica le password Oracle da Windows Credential Manager nelle variabili
  d'ambiente nominate da password_env nel file profili, poi avvia Copilot CLI.
  Nessun modulo esterno, nessuna password scritta in file o mostrata a video.

.EXAMPLE
  # Prima volta: chiede le password mancanti, le salva in Credential Manager
  # (target "60sTech/<NOME_VARIABILE>") e avvia Copilot CLI.
  .\Start-ClaudeOracle.ps1 -ProfilesFile "$env:USERPROFILE\.oracle-profiles.json"

.EXAMPLE
  # Cambiare una password salvata (la richiede di nuovo per tutte le variabili):
  .\Start-ClaudeOracle.ps1 -Update

.EXAMPLE
  # Solo caricare le variabili in questa finestra PowerShell, senza avviare Claude:
  . .\Start-ClaudeOracle.ps1 -NoLaunch
#>
[CmdletBinding()]
param(
    [string]$ProfilesFile = "$env:USERPROFILE\.oracle-profiles.json",
    [switch]$Update,
    [switch]$NoLaunch,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CopilotArgs
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $ProfilesFile)) {
    throw "File profili non trovato: $ProfilesFile  (copia templates/mcp-oracle-profiles.example.json fuori da Git, rinominalo e metti host/porta/servizio/utente reali)"
}

# --- Accesso a Windows Credential Manager (advapi32), nessun modulo esterno ---
if (-not ('WinCred' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;

public static class WinCred
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    private struct CREDENTIAL
    {
        public uint Flags;
        public uint Type;
        public string TargetName;
        public string Comment;
        public System.Runtime.InteropServices.ComTypes.FILETIME LastWritten;
        public uint CredentialBlobSize;
        public IntPtr CredentialBlob;
        public uint Persist;
        public uint AttributeCount;
        public IntPtr Attributes;
        public string TargetAlias;
        public string UserName;
    }

    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool CredWrite([In] ref CREDENTIAL credential, uint flags);

    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool CredRead(string target, uint type, uint flags, out IntPtr credential);

    [DllImport("advapi32.dll", SetLastError = true)]
    private static extern void CredFree(IntPtr credential);

    private const uint CRED_TYPE_GENERIC = 1;
    private const uint CRED_PERSIST_LOCAL_MACHINE = 2;

    public static bool Write(string target, string userName, string secret)
    {
        byte[] blob = Encoding.Unicode.GetBytes(secret);
        IntPtr blobPtr = Marshal.AllocHGlobal(blob.Length);
        try
        {
            Marshal.Copy(blob, 0, blobPtr, blob.Length);
            CREDENTIAL cred = new CREDENTIAL();
            cred.Type = CRED_TYPE_GENERIC;
            cred.TargetName = target;
            cred.UserName = userName;
            cred.CredentialBlobSize = (uint)blob.Length;
            cred.CredentialBlob = blobPtr;
            cred.Persist = CRED_PERSIST_LOCAL_MACHINE;
            return CredWrite(ref cred, 0);
        }
        finally { Marshal.FreeHGlobal(blobPtr); }
    }

    public static string Read(string target)
    {
        IntPtr ptr;
        if (!CredRead(target, CRED_TYPE_GENERIC, 0, out ptr)) return null;
        try
        {
            CREDENTIAL cred = (CREDENTIAL)Marshal.PtrToStructure(ptr, typeof(CREDENTIAL));
            if (cred.CredentialBlobSize == 0) return string.Empty;
            byte[] blob = new byte[cred.CredentialBlobSize];
            Marshal.Copy(cred.CredentialBlob, blob, 0, blob.Length);
            return Encoding.Unicode.GetString(blob);
        }
        finally { CredFree(ptr); }
    }
}
'@
}

# --- Raccogli password_env (+ utente DB) dai profili ---
$config = Get-Content -LiteralPath $ProfilesFile -Raw | ConvertFrom-Json
$wanted = [ordered]@{}
foreach ($profile in $config.profiles.PSObject.Properties) {
    foreach ($endpointName in @('ro', 'rw')) {
        $endpoint = $profile.Value.$endpointName
        if ($null -ne $endpoint -and $endpoint.password_env) {
            $wanted[$endpoint.password_env] = $endpoint.user
        }
    }
}
if ($wanted.Count -eq 0) { throw "Nessun password_env trovato in $ProfilesFile" }

$loaded = @()
foreach ($envName in $wanted.Keys) {
    $target = "60sTech/$envName"
    $secret = $null
    if (-not $Update) { $secret = [WinCred]::Read($target) }

    if ([string]::IsNullOrEmpty($secret)) {
        $secure = Read-Host "Password per $envName (utente DB: $($wanted[$envName])) - viene salvata in Credential Manager" -AsSecureString
        $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        try { $secret = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
        finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
        if ([string]::IsNullOrEmpty($secret)) { throw "Password vuota per $envName, interrotto." }
        if (-not [WinCred]::Write($target, $wanted[$envName], $secret)) {
            throw "Salvataggio in Credential Manager fallito per $target (errore Win32 $([Runtime.InteropServices.Marshal]::GetLastWin32Error()))"
        }
        Write-Host "Salvata in Credential Manager: $target"
    }

    # Solo in questa sessione e nei processi figli (Copilot CLI / server MCP).
    [Environment]::SetEnvironmentVariable($envName, $secret, 'Process')
    $loaded += $envName
    $secret = $null
}

$env:ORACLE_PROFILES_FILE = (Resolve-Path -LiteralPath $ProfilesFile).Path
Write-Host "Variabili caricate (valori non mostrati): $($loaded -join ', ')"
Write-Host "ORACLE_PROFILES_FILE = $env:ORACLE_PROFILES_FILE"

if ($NoLaunch) {
    Write-Host "Ora in questa finestra puoi avviare:  copilot"
    return
}

try {
    & copilot @CopilotArgs
}
finally {
    foreach ($envName in $loaded) {
        [Environment]::SetEnvironmentVariable($envName, $null, 'Process')
    }
    Write-Host "Variabili password rimosse dalla sessione."
}
