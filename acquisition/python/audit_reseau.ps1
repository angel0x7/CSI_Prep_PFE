# WISEE - audit du reseau (PC, reseau WISEE_CSI, Wi-Fi environnants). Ne modifie rien.
# Usage (PowerShell, depuis PFE\code\wisee) :
#   powershell -ExecutionPolicy Bypass -File audit_reseau.ps1
# Resultat : data\audit_reseau_AAAAMMJJ_HHMMSS.txt  (environ 2 minutes)
$ErrorActionPreference = "Continue"
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$out = Join-Path $PSScriptRoot "data\audit_reseau_$stamp.txt"
New-Item -ItemType Directory -Force -Path (Split-Path $out) | Out-Null
function Section($titre) { "`r`n==================== $titre ====================" | Out-File $out -Append -Encoding utf8 }
function Ecrit($x) { $x | Out-String -Width 250 | Out-File $out -Append -Encoding utf8 }

"Audit reseau WISEE - $(Get-Date)" | Out-File $out -Encoding utf8
Write-Host "Audit en cours (environ 2 min)..."

Section "1. Interface Wi-Fi du PC"
Ecrit (netsh wlan show interfaces)
Section "2. Cartes reseau actives"
Ecrit (Get-NetIPConfiguration | Format-List InterfaceAlias, InterfaceIndex, IPv4Address, IPv4DefaultGateway, NetProfile)
Ecrit (Get-NetIPInterface -AddressFamily IPv4 | Sort-Object InterfaceMetric | Format-Table InterfaceAlias, InterfaceMetric, ConnectionState -AutoSize)
Section "3. Routes IPv4"
Ecrit (route print -4)
Section "4. Reglages avances de la carte Wi-Fi (economie d'energie, itinerance...)"
$wifi = Get-NetAdapter | Where-Object { $_.Status -eq "Up" -and ($_.InterfaceDescription -match "Wi-?Fi|Wireless|802\.11|WLAN") }
foreach ($a in $wifi) { Ecrit ($a | Format-List Name, InterfaceDescription, LinkSpeed, MacAddress); Ecrit (Get-NetAdapterAdvancedProperty -Name $a.Name | Format-Table DisplayName, DisplayValue -AutoSize) }
Ecrit (powercfg /query SCHEME_CURRENT 19cbb8fa-5279-450e-9fac-8a3d5fedd0c1 2>&1)

Section "5. Programmes qui ecoutent le port UDP 5005 + scripts Python en cours"
Ecrit (Get-NetUDPEndpoint -LocalPort 5005 -ErrorAction SilentlyContinue | ForEach-Object { $p = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue; [pscustomobject]@{Adresse=$_.LocalAddress; Port=$_.LocalPort; PID=$_.OwningProcess; Programme=$p.ProcessName} } | Format-Table -AutoSize)
Ecrit (Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Format-Table ProcessId, CommandLine -AutoSize -Wrap)

Section "6. Pings (20 par appareil)"
foreach ($ip in @("192.168.4.1","192.168.4.201","192.168.4.202","192.168.4.203","192.168.4.204")) {
    Write-Host "  ping $ip"
    Ecrit ("--- $ip"); Ecrit (ping -n 20 -w 500 $ip)
}

Section "7. Appareils presents sur 192.168.4.x (balayage + ARP)"
Write-Host "  balayage 192.168.4.x"
foreach ($i in (1..101 + 201..210)) { ping -n 1 -w 80 "192.168.4.$i" | Out-Null }
Ecrit (arp -a | Select-String "192.168.4.")

Section "8. Reseaux Wi-Fi environnants (tous les points d'acces, canaux, signal)"
Ecrit (netsh wlan show networks mode=bssid)

Section "9. Pare-feu (profils)"
Ecrit (Get-NetFirewallProfile | Format-Table Name, Enabled, DefaultInboundAction -AutoSize)

Section "10. Rapport Wi-Fi Windows : deconnexions recentes"
Ecrit (Get-WinEvent -LogName "Microsoft-Windows-WLAN-AutoConfig/Operational" -MaxEvents 40 -ErrorAction SilentlyContinue | Format-Table TimeCreated, Id, Message -AutoSize -Wrap)

Write-Host "Termine : $out"
