# Evolution 0.5 no iPhone

Na abertura do app, toque em um projeto de Documentos no seletor inicial. Ele entrega o caminho à Godot antes da inicialização do editor. **Gerenciador completo** abre o gerenciador clássico para criar e importar. Esse gerenciador ainda pede reabertura ao entrar no editor. Trocar de um projeto nativo aberto para outro também permanece pendente.

No editor, Play salva as alterações pelo fluxo padrão, exporta o projeto para uma pasta temporária e abre a aba **Jogo**. A pausa da própria aba usa a sessão do depurador. Stop encerra a sessão e recupera a aba anterior se você ainda estiver em Jogo. Para comparar o desempenho com o player Metal da versão anterior, desative **run/ios/play_in_game_tab** nas configurações do editor. O modo Metal anterior requer reabertura.

## Isolamento e compatibilidade

O editor conserva o processo nativo e a renderização Metal. A aba Jogo usa o template oficial WebAssembly de depuração da Godot 4.5-stable em WKWebView, com WebGL 2, renderizador Compatibility e uma thread. O sistema gerencia o processo WebKit. O projeto tem a própria SceneTree, instância de GDScript, configuração de ações e autoloads. Projetos que dependem de shaders exclusivos de Mobile/Forward+, extensões nativas ou APIs de iOS precisam do modo nativo.

O Play serve os arquivos exportados em loopback com uma rota aleatória por sessão. O depurador da Godot conecta por WebSocket local. O protocolo Web permite inspeção e suspensão da árvore. A implementação Web do RemoteDebuggerPeer não permite bloquear a thread principal para o depurador de scripts. A sessão usa armazenamento temporário, inclusive para user://. Stop descarta esse armazenamento.

A biblioteca estática nativa do port contém Main, OS_IOS e o delegado UIKit. Na 4.5, a inicialização configura ProjectSettings, caminhos, servidores e a fila de renderização antes da criação do editor. Uma segunda SceneTree dentro da prévia compartilharia esses serviços com o editor. Uma troca nativa segura ainda precisa encerrar importações e trabalhos em andamento, restaurar os serviços de cada projeto e provar que salvar após a troca escreve no projeto correto.

## Verificação

| Ensaio | Resultado e alcance |
|---|---|
| Exportação e execução Web | A Godot oficial 4.5 exportou as duas cenas e os scripts. Dez sessões em Chromium executaram autoload, corpos físicos 2D e 3D, animação, áudio PCM com sinal medido no Web Audio, evento de toque, ação de teclado e mudança de cena. Uma execução adicional abriu diretamente a segunda cena. |
| Depurador | O editor Linux 4.5 conectou ao jogo Web, enviou o comando de suspensão usado pela aba Jogo e depois o de retomada. Em uma execução o contador ficou em 50 durante a pausa e avançou até 54 depois. |
| Exportação de projetos | O exportador produziu um PCK com cabeçalho GDPC, um EXE PE32+ x86-64 com seu PCK e um APK ARM64 de diagnóstico. O apksigner verificou as assinaturas v2 e v3. Execução de EXE e APK em dispositivo continua pendente. |
| Código do editor | Oito unidades C++ passaram na verificação de sintaxe com IOS_ENABLED e cabeçalhos gerados da 4.5 em Linux. O build da Apple verifica separadamente Objective-C++, link e empacotamento. |
| iPhone 13 | As capturas da versão anterior registram 50,31 FPS no editor, 58,55 FPS em WARFRONT e Game Mode ativo. FPS, gamepad físico, teclado e mouse no iOS, memória Metal/WebKit, temperatura e áudio no alto-falante da 0.5 aguardam ensaio no aparelho. |

O WARFRONT: REBORN do repositório riftsdev/FPS3d também entrou em combate por toque no Chromium com o mesmo shell e a Godot 4.5. A captura mostra radar, cronômetro e controles durante a partida na revisão 82cc7fd. A versão instalada no telefone pode diferir desta revisão.

![Partida do WARFRONT no runtime Web em Linux](tests/warfront-web.png)

Para repetir os ensaios, copie tests/runtime para uma pasta temporária, copie ios/player.html para a raiz dessa pasta e instale o template Web 4.5.stable. Execute a Godot 4.5 com --headless --path PASTA --import e depois --headless --path PASTA --export-debug Web /caminho/de/saida/game.html. Crie a pasta de saída antes da exportação. Com Playwright para Python instalado, execute:

```sh
python tests/play_web.py /caminho/de/saida --chromium /caminho/chromium
python tests/test_debugger.py /caminho/de/saida --chromium /caminho/chromium --godot /caminho/godot
```

No iPhone, compare dez ciclos de Play e Stop em uma cópia do WARFRONT. Em Instruments, acompanhe o app **e** WebContent, registre o pico durante a exportação e o uso após estabilizar a cada Stop. A remoção da view, do delegate e dos arquivos temporários foi investigada em código. A ausência de vazamentos depende da medição no dispositivo.

## Compilar o jogo pelo GitHub

O workflow opcional compila a revisão salva no repositório do jogo. No iPhone, alterações locais precisam chegar ao repositório para entrarem no build. O usuário inicia a execução pela própria conta do GitHub. O editor não recebe token pessoal ou certificado de distribuição.

No repositório do jogo, adicione o exemplo abaixo em .github/workflows/jogo.yml. Ajuste o preset ao nome em export_presets.cfg. O formato pode ser Web, PCK, Windows, Android ou iOS. Para iOS, configure o Team ID, o identificador do app e a opção de exportar somente o projeto Xcode. O runner macOS monta um IPA para assinatura posterior.

```yaml
name: Compilar meu jogo
on: workflow_dispatch
permissions:
  contents: read
jobs:
  build:
    uses: riftsdev/Godot-Mobile-iOS/.github/workflows/export-game.yml@0e9a821cf3135afd714f568476b9d5deb12aa5a6
    with:
      project: .
      format: Android
      preset: Android
```

O ZIP editável permanece em Projeto → Central de exportação. O PCK e o exportador Web usam presets da Godot. O pacote do editor inclui os templates Web de uma thread de depuração e distribuição.
