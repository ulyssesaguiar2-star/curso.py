#!/usr/bin/env bash
#
# criar_kali_persistente.sh
#
# Automatiza a criação de um pendrive Kali Linux Live USB com partição
# de persistência (com opção de criptografia LUKS).
#
# Uso:
#   sudo ./criar_kali_persistente.sh -i caminho/para/kali.iso -d /dev/sdX [-e] [-y]
#
# Opções:
#   -i  Caminho para o arquivo .iso do Kali Linux (obrigatório)
#   -d  Device do pendrive, ex: /dev/sdb (obrigatório, SEM número de partição)
#   -e  Cria a partição de persistência criptografada com LUKS (opcional)
#   -y  Pula a confirmação interativa (use com cuidado)
#
# Requisitos: parted, dd, mkfs.ext4, e (se usar -e) cryptsetup.
# Deve ser executado como root (sudo).

set -euo pipefail

ISO=""
DEVICE=""
ENCRYPT=0
SKIP_CONFIRM=0

usage() {
    echo "Uso: sudo $0 -i kali.iso -d /dev/sdX [-e] [-y]"
    echo "  -i  Caminho do arquivo ISO do Kali"
    echo "  -d  Device do pendrive (ex: /dev/sdb), sem número de partição"
    echo "  -e  Persistência criptografada (LUKS)"
    echo "  -y  Não pedir confirmação"
    exit 1
}

while getopts "i:d:eyh" opt; do
    case "$opt" in
        i) ISO="$OPTARG" ;;
        d) DEVICE="$OPTARG" ;;
        e) ENCRYPT=1 ;;
        y) SKIP_CONFIRM=1 ;;
        h) usage ;;
        *) usage ;;
    esac
done

if [[ -z "$ISO" || -z "$DEVICE" ]]; then
    echo "Erro: -i e -d são obrigatórios." >&2
    usage
fi

if [[ $EUID -ne 0 ]]; then
    echo "Erro: execute como root (sudo)." >&2
    exit 1
fi

if [[ ! -f "$ISO" ]]; then
    echo "Erro: ISO não encontrada em '$ISO'." >&2
    exit 1
fi

if [[ ! -b "$DEVICE" ]]; then
    echo "Erro: '$DEVICE' não é um block device válido." >&2
    exit 1
fi

# Recusa qualquer device que pareça ser um disco do sistema (ex: contém partição montada em /)
if grep -qs "^${DEVICE}[0-9]* / " /proc/mounts; then
    echo "Erro: '$DEVICE' parece conter a partição raiz do sistema. Abortando por segurança." >&2
    exit 1
fi

for cmd in parted dd mkfs.ext4 lsblk blockdev; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "Erro: comando '$cmd' não encontrado." >&2; exit 1; }
done
if [[ $ENCRYPT -eq 1 ]]; then
    command -v cryptsetup >/dev/null 2>&1 || { echo "Erro: comando 'cryptsetup' não encontrado (necessário para -e)." >&2; exit 1; }
fi

echo "=== Resumo ==="
echo "ISO:              $ISO"
echo "Device:            $DEVICE"
echo "Persistência LUKS: $([[ $ENCRYPT -eq 1 ]] && echo sim || echo não)"
echo "==============="
lsblk "$DEVICE"
echo ""
echo "!!! ATENÇÃO: TODOS OS DADOS EM $DEVICE SERÃO APAGADOS !!!"

if [[ $SKIP_CONFIRM -ne 1 ]]; then
    read -r -p "Digite exatamente 'CONFIRMO' para continuar: " CONFIRMATION
    if [[ "$CONFIRMATION" != "CONFIRMO" ]]; then
        echo "Cancelado pelo usuário."
        exit 1
    fi
fi

echo "[1/6] Desmontando quaisquer partições de $DEVICE..."
for part in "${DEVICE}"?*; do
    [[ -b "$part" ]] && umount "$part" 2>/dev/null || true
done

echo "[2/6] Gravando a ISO em $DEVICE (isso pode demorar vários minutos)..."
dd if="$ISO" of="$DEVICE" bs=4M status=progress oflag=sync
sync
partprobe "$DEVICE" 2>/dev/null || true
sleep 2

echo "[3/6] Calculando espaço livre restante no device..."
ISO_SIZE_BYTES=$(stat -c%s "$ISO")
DEVICE_SIZE_BYTES=$(blockdev --getsize64 "$DEVICE")
# margem de segurança de 5MB após o fim da ISO
START_MB=$(( (ISO_SIZE_BYTES / 1024 / 1024) + 5 ))
DEVICE_SIZE_MB=$(( DEVICE_SIZE_BYTES / 1024 / 1024 ))

if (( START_MB >= DEVICE_SIZE_MB - 100 )); then
    echo "Erro: o pendrive não tem espaço livre suficiente após a ISO para criar a partição de persistência." >&2
    echo "Tamanho da ISO: ${START_MB}MB | Tamanho do pendrive: ${DEVICE_SIZE_MB}MB" >&2
    exit 1
fi

echo "[4/6] Criando partição de persistência (${START_MB}MB até o fim do disco)..."
parted --script "$DEVICE" mkpart primary ext4 "${START_MB}MiB" "100%"
partprobe "$DEVICE" 2>/dev/null || true
sleep 2

# Descobre o nome da nova partição (última partição listada)
NEW_PART=$(lsblk -lnpo NAME "$DEVICE" | tail -n1)
if [[ -z "$NEW_PART" || "$NEW_PART" == "$DEVICE" ]]; then
    echo "Erro: não foi possível identificar a nova partição criada em $DEVICE." >&2
    exit 1
fi
echo "Partição de persistência criada: $NEW_PART"

echo "[5/6] Formatando $NEW_PART..."
if [[ $ENCRYPT -eq 1 ]]; then
    echo "Configurando LUKS em $NEW_PART. Você será solicitado a definir uma senha."
    cryptsetup luksFormat "$NEW_PART"
    cryptsetup open "$NEW_PART" kali_persistence
    mkfs.ext4 -L persistence /dev/mapper/kali_persistence
    MOUNT_TARGET="/dev/mapper/kali_persistence"
else
    mkfs.ext4 -L persistence "$NEW_PART"
    MOUNT_TARGET="$NEW_PART"
fi

echo "[6/6] Configurando persistence.conf..."
MNT_DIR=$(mktemp -d)
mount "$MOUNT_TARGET" "$MNT_DIR"
echo "/ union" > "$MNT_DIR/persistence.conf"
sync
umount "$MNT_DIR"
rmdir "$MNT_DIR"

if [[ $ENCRYPT -eq 1 ]]; then
    cryptsetup close kali_persistence
fi

echo ""
echo "=== Concluído ==="
echo "Pendrive pronto em $DEVICE com partição de persistência em $NEW_PART."
echo ""
echo "Ao dar boot pelo pendrive, no menu do GRUB escolha:"
if [[ $ENCRYPT -eq 1 ]]; then
    echo "  'Live USB Encrypted Persistence'"
else
    echo "  'Live USB Persistence'"
fi
