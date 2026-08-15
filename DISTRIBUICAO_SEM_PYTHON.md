# Distribuição sem Python para usuários finais

O usuário final não precisa instalar Python. A forma recomendada é gerar o arquivo `JOAOZINH_OPTIMIZER_PORTATIL.zip` em uma máquina Windows de compilação ou automaticamente pelo GitHub Actions incluído neste projeto.

## Compilação automática pelo GitHub

Crie um repositório no GitHub e envie a pasta inteira do projeto, incluindo `.github/workflows/build-windows.yml`. Depois abra a aba **Actions**, selecione **Gerar JOAOZINH OPTIMIZER Portátil** e clique em **Run workflow**. Ao finalizar, o GitHub mostrará um artefato chamado `JOAOZINH_OPTIMIZER_PORTATIL` para baixar.

## O que enviar para quem vai usar

Envie o ZIP gerado pelo workflow. A pessoa deve extrair a pasta inteira e abrir `INICIAR_JOAOZINH.bat`. Ela não precisa de Python, VS Code ou arquivos de código-fonte.

> Não distribua somente o arquivo `JOAOZINH_OPTIMIZER.exe`. A pasta `_internal` ao lado dele contém componentes obrigatórios do aplicativo.

## Atenção de segurança

Como o executável não possui assinatura de código, o Windows pode exibir um aviso de reputação. Publique somente arquivos que você compilou ou revisou e, antes de distribuir amplamente, considere usar assinatura de código.
