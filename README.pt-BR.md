# SAJ R6 Local — Integração para Home Assistant

[![Licença: MIT](https://img.shields.io/badge/Licen%C3%A7a-MIT-blue.svg)](LICENSE)
[![Versão](https://img.shields.io/badge/vers%C3%A3o-1.1.1-brightgreen.svg)](CHANGELOG.md)
[![IoT Class: Local Polling](https://img.shields.io/badge/IoT%20Class-Local%20Polling-green.svg)](https://developers.home-assistant.io/docs/creating_integration_manifest/#iot-class)

**SAJ R6 Local** (`saj_r6_local`) é uma integração personalizada **exclusivamente de leitura** e 100% local para o Home Assistant, projetada para monitorar inversores fotovoltaicos **SAJ da linha R6** diretamente pela rede LAN via **Modbus TCP** (porta `502`).

> **English:** See [README.md](README.md).

## Principais Recursos

- **100% Local e Sem Nuvem:** Comunicação direta com o inversor pela rede local; funciona sem internet e não requer login SAJ, senha ou token de API.
- **Exclusivamente de Leitura:** Implementa apenas **Modbus Function Code `0x03` (Read Holding Registers)** sobre três blocos fixos e auditáveis. Não existe nenhuma função de escrita ou controle no código.
- **Pronto para o Painel de Energia:** Sensores de energia com `device_class: energy` e `state_class: total_increasing` (`kWh`), recomendando o contador de energia acumulada total como fonte de produção solar.
- **Monitoramento Individual dos 3 MPPTs:** Tensão, corrente e potência individuais de PV1, PV2 e PV3, potência CC total, eficiência instantânea de conversão, utilização da potência nominal e diferença percentual entre MPPTs.
- **Comportamento Limpo à Noite:** Quando o inversor desliga por ausência de sol, os sensores ficam `unavailable` (nunca convertidos em geração zero falsa), sem tempestade de logs, com recuperação automática ao amanhecer.
- **Configuração Completa pela UI:** Cadastro gráfico, escolha do intervalo de atualização (`30s`, `60s`, `120s`, `300s`) e **Reconfiguração de IP** preservando todas as entidades e histórico.
- **Zero Dependências Externas:** Biblioteca assíncrona pura em Python stdlib (`asyncio`, `struct`, `ipaddress`).

## Equipamentos Testados

| Fabricante | Modelo | Potência Nominal | MPPTs | Rede Elétrica | Comunicação | Status |
| --- | --- | --- | --- | --- | --- | --- |
| SAJ | **R6-10K-S3** | 10.000 W | 3 | Trifásica 127/220 V, 60 Hz | Módulo Wi-Fi SAJ (Modbus TCP :502) | **Validado** |

> A compatibilidade com outros modelos da linha SAJ R6 ainda **não** foi validada em equipamento real.

## Entidades Disponibilizadas

- **Rede, Saída CA e Térmico (6):** Potência de geração CA (`W`), Potência fotovoltaica CC total (`W`), Tensão da rede (`V`), Corrente da rede (`A`), Frequência da rede (`Hz`), Temperatura do inversor (`°C`).
- **Entradas Fotovoltaicas (9):** Tensão (`V`), Corrente (`A`) e Potência (`W`) para PV1, PV2 e PV3.
- **Acumuladores de Energia (4):** Energia hoje, mês, ano e total acumulada (`kWh`, `TOTAL_INCREASING`).
- **Métricas Derivadas e Diagnóstico (4):** Eficiência de conversão (`%`), Utilização da potência nominal (`%`), Diferença entre MPPTs (`%`), Última atualização bem-sucedida (`timestamp`).
- **Sensor Binário (1):** Disponibilidade da comunicação (`connectivity`).

## Instalação

O **SAJ R6 Local** está disponível oficialmente no catálogo padrão do **Home Assistant Marketplace / HACS**:

1. Abra **Configurações → Marketplace** (ou **HACS** em versões anteriores ao HA 2026.11).
2. Pesquise por **SAJ R6 Local** e clique em **Instalar**.
3. Reinicie o Home Assistant se solicitado e acesse **Configurações → Dispositivos e serviços → Adicionar integração → SAJ R6 Local**.

Consulte o guia completo em [docs/installation.md](docs/installation.md) para instalação manual, atualização e desinstalação.

## Documentação

- [Manual de Instalação, Atualização e Desinstalação](docs/installation.md)
- [Configuração, Painel de Energia e Integração com Shelly Pro 3EM](docs/configuration.md)
- [Protocolo Modbus e Mapa de Registradores](docs/registers.md)
- [Solução de Problemas](docs/troubleshooting.md)
- [Dashboards Lovelace prontos (YAML)](docs/dashboard.yaml)
- [Política de Segurança](SECURITY.md)
- [Guia de Contribuição](CONTRIBUTING.md)

## Aviso de Segurança de Rede

O protocolo Modbus TCP tradicional não possui autenticação nem criptografia. Embora esta integração opere exclusivamente em modo leitura, recomenda-se isolar o inversor em uma VLAN IoT e restringir a porta TCP `502` no firewall apenas para o IP do Home Assistant. Consulte [SECURITY.md](SECURITY.md).

## Licença

Distribuído sob a [Licença MIT](LICENSE).
