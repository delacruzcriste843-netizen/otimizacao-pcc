# JOAOZINH OPTIMIZER — arquitetura e limites de segurança

## Objetivo

Aplicativo desktop para Windows 10/11 64-bit que apresenta diagnóstico local, manutenção segura e ações transparentes de preparação para jogos. O produto não promete ganhos de FPS ou latência e não coleta nem transmite dados do computador.

## Tecnologia

| Componente | Escolha | Finalidade |
| --- | --- | --- |
| Interface | Python 3.11 + PySide6 | Aplicação nativa com tema gaming e telas responsivas. |
| Telemetria local | `psutil` + APIs do Windows opcionais | CPU, RAM, disco, processos, rede e uptime. |
| Operações Windows | `subprocess` com lista permitida | Executa somente comandos explícitos, registrados e confirmados. |
| Empacotamento | PyInstaller no Windows | Gera `JOAOZINH_OPTIMIZER.exe` localmente. |
| Registro | Arquivo no Desktop do usuário | Auditoria local de comandos, resultados e erros. |

## Modelo de segurança

1. **Nenhum comando é executado por clique único.** Operações que alteram o sistema exibem aviso, impacto e confirmação.
2. **Administrador somente quando necessário.** O aplicativo detecta permissões elevadas e pode ser reiniciado pelo usuário com UAC.
3. **Lista permitida de comandos.** Não há execução arbitrária de comandos digitados pelo usuário.
4. **Sem limpeza de dados pessoais.** Documentos, Downloads, Imagens, Vídeos e Área de Trabalho não entram na rotina de limpeza.
5. **Restauração registrada.** Alterações reversíveis em plano de energia e inicialização são anotadas no arquivo de estado local.
6. **Serviços essenciais protegidos.** O aplicativo não desativa Defender, Firewall, Windows Update ou serviços críticos.

## Limitações conscientes

- Temperatura e GPU dependem de sensores/drivers expostos pelo Windows; se indisponíveis, a interface informa isso em vez de estimar valores.
- A compilação `.exe` deve ocorrer em Windows; não há empacotamento Windows confiável a partir do ambiente Linux.
- Ferramentas DISM/SFC, otimização de disco, renovação de IP e manipulação de inicialização exigem confirmação e podem precisar de UAC.
