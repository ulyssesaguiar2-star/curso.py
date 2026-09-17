# Kali Linux Live USB com Persistência

Script que automatiza a criação de um pendrive Kali Linux Live USB com
partição de persistência, para que arquivos e configurações sejam mantidos
entre reinicializações.

## O que o script faz automaticamente

1. Grava a ISO do Kali no pendrive (`dd`)
2. Calcula o espaço livre restante no device
3. Cria uma partição adicional nesse espaço livre
4. Formata a partição como `ext4` com o label `persistence`
   (ou configura LUKS antes, se `-e` for usado)
5. Cria o arquivo `persistence.conf` com o conteúdo `/ union`

## O que você precisa fazer manualmente

- Ter um Linux disponível para rodar o script (não funciona no Windows)
- Baixar a ISO do Kali em https://www.kali.org/get-kali/
- Conectar o pendrive e identificar o device correto com `lsblk`
- Rodar o script com `sudo`
- No boot do pendrive, escolher a opção de persistência no menu do GRUB

## Uso

```bash
chmod +x criar_kali_persistente.sh

# Persistência simples
sudo ./criar_kali_persistente.sh -i ~/Downloads/kali-linux-2024.iso -d /dev/sdb

# Persistência criptografada (LUKS)
sudo ./criar_kali_persistente.sh -i ~/Downloads/kali-linux-2024.iso -d /dev/sdb -e
```

Substitua `/dev/sdb` pelo device real do seu pendrive (confirme com `lsblk`
antes — **use o device inteiro, sem número de partição**, ex: `/dev/sdb`,
não `/dev/sdb1`).

## Segurança

- O script apaga **todos os dados** do pendrive informado.
- Ele pede confirmação explícita (`CONFIRMO`) antes de gravar, a menos que
  `-y` seja passado.
- Ele se recusa a rodar se o device informado contiver a partição raiz do
  sistema atual, como proteção básica contra apontar para o disco errado.
- Ainda assim, **confira o device com `lsblk` antes de rodar** — essa é a
  causa mais comum de perda de dados nesse tipo de operação.

## No boot

Depois de gravado, ao iniciar o computador pelo pendrive, no menu do GRUB
do Kali escolha:

- `Live USB Persistence` (modo simples)
- `Live USB Encrypted Persistence` (se usou `-e`, será pedida a senha do LUKS)
