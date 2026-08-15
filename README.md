# JOAOZINH OPTIMIZER

Aplicativo Windows para diagnóstico local, manutenção segura e preparação transparente para jogos, especialmente FiveM/GTA V. O projeto foi desenhado para **Windows 10 e Windows 11 64-bit**.

> O software não promete FPS, ping ou limpeza milagrosos. As operações explicam o impacto, pedem confirmação e registram resultado no computador local.

## Recursos implementados

| Área | Recursos |
| --- | --- |
| Dashboard | CPU, RAM, disco, GPU exposta pelo Windows, temperaturas quando sensores existem, versão do Windows e uptime. |
| Otimização rápida | Limpeza de temporários/caches seguros, Flush DNS e DISM CheckHealth com progresso e log. |
| Gaming / FiveM | Plano Alto desempenho, Flush DNS, monitor de processos e restauração do plano registrado. |
| Limpeza | Estimativa de espaço e seleção de temporários, cache de shaders, cache do FiveM e logs locais; não inclui arquivos pessoais. |
| Rede | Ping, teste DNS, conectividade, Flush DNS e renovação de IP confirmada. |
| SSD / HD | Exibe unidades e chama TRIM ou desfragmentação nativos somente após confirmação explícita. |
| Reparar Windows | DISM CheckHealth/ScanHealth/RestoreHealth e SFC `/scannow`. |
| Inicialização | Leitura de itens de inicialização; altera somente itens em `HKCU\...\Run`, com cópia para restauração. |
| Diagnóstico | Relatório local de sistema e processos. |
| Segurança | Ponto de restauração sob demanda, UAC apenas quando necessário, log em `Desktop\Joaozinh_Optimizer.log`. |
| Atualizações | Painel para colar código, descrever alterações, salvar rascunhos e exportar ZIPs de revisão sem executar o conteúdo. |

### Perfil de sensibilidade FiveM

Na tela **Gaming / FiveM**, o controle de 1 a 20 ajusta a sensibilidade oficial do mouse do Windows para a sessão de jogo. Ao aplicar, o software salva o valor anterior e permite restaurá-lo depois. O perfil **não modifica arquivos do FiveM/GTA V**, não cria macro, não automatiza mira e não altera a sensibilidade interna de uma conta ou servidor.

### Painel de atualizações de código

Abra **Atualizações** no menu. Informe um título, descreva a mudança e cole o trecho de código ou mensagem de erro. Use **Salvar rascunho local** para guardar o conteúdo ou **Exportar pacote para enviar** para criar um ZIP na Área de Trabalho. Anexe esse ZIP na conversa para que a próxima atualização seja preparada. O painel não executa o conteúdo colado.

## Melhoria de desempenho do painel

A telemetria do dashboard foi separada da interface: leituras rápidas de CPU, RAM, disco e uptime são coletadas em segundo plano. Consultas mais lentas, como GPU e versão do Windows, ficam em cache e são renovadas sob demanda ou periodicamente. Enquanto a janela está sendo arrastada/redimensionada, atualizações são adiadas para reduzir repinturas. No topo, é possível pausar o painel, atualizar manualmente ou selecionar o intervalo entre 1 e 10 segundos.

## Executar no Windows

1. Extraia o pacote em uma pasta sem restrições, por exemplo `C:\Apps\JoaozinhOptimizer`.
2. Instale o [Python 3.11 ou superior](https://www.python.org/downloads/windows/) e marque **Add Python to PATH** durante a instalação.
3. Clique duas vezes em `run.bat`. Na primeira execução, ele cria o ambiente e instala as dependências.
4. Para funções de reparo, renovação de IP, ponto de restauração ou otimização de unidade, confirme a solicitação UAC quando o programa pedir.

## Criar o executável

1. Em um computador de compilação, instale o **Python 3.12** e execute `build_exe.bat` no Windows.
2. Ao fim, o arquivo `JOAOZINH_OPTIMIZER_PORTATIL.zip` será criado na pasta principal do projeto.
3. Envie o ZIP inteiro para outras pessoas. Elas devem extrair tudo e abrir `INICIAR_JOAOZINH.bat`.

Quem recebe o pacote portátil não precisa instalar Python. Não envie somente o arquivo `JOAOZINH_OPTIMIZER.exe`: ele depende da pasta `_internal` criada ao lado dele, incluindo a DLL do Python. O script chama `python -m PyInstaller` pelo ambiente virtual e continua sem ícone customizado se o arquivo de ícone não existir.

### Gerar para outras pessoas sem instalar Python

O projeto inclui a automação `.github/workflows/build-windows.yml`. Ao enviar o projeto a um repositório GitHub e executar esse workflow, será criado um artefato chamado `JOAOZINH_OPTIMIZER_PORTATIL`, pronto para baixar e distribuir. Consulte `DISTRIBUICAO_SEM_PYTHON.md` para o passo a passo completo.

## Testes

Com o ambiente virtual ativado, execute:

```bat
python -m unittest discover -s tests -v
```

## Limites e práticas de segurança

- Não desativa Defender, Firewall, Windows Update ou serviços essenciais.
- Não apaga documentos, downloads, imagens, vídeos ou itens da Área de Trabalho.
- Não executa comandos arbitrários digitados pelo usuário.
- Não transmite a telemetria para serviços externos.
- Temperaturas e alguns detalhes de GPU dependem de sensores/drivers disponíveis; o aplicativo mostra `Não disponível` quando não há fonte segura.
- Antes de reparos profundos, crie um ponto de restauração pela tela **Configurações**.

## Estrutura

```text
JOAOZINH_OPTIMIZER/
├── assets/                 # Ícone PNG e ICO
├── scripts/                # Conversão do ícone
├── src/joaozinh_optimizer/ # Interface, monitoramento e ações Windows
├── tests/                  # Testes de segurança básicos
├── main.py                 # Inicialização do aplicativo
├── run.bat                 # Executar em desenvolvimento
├── setup_windows.bat       # Instalar dependências
└── build_exe.bat           # Empacotar o .exe com PyInstaller
```
