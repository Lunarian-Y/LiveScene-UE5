#include "LiveSceneGameMode.h"
#include "LiveSceneExplorerPawn.h"

ALiveSceneGameMode::ALiveSceneGameMode()
{
    DefaultPawnClass = ALiveSceneExplorerPawn::StaticClass();
}
