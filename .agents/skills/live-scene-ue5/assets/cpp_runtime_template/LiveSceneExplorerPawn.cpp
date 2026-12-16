#include "LiveSceneExplorerPawn.h"

#include "Camera/CameraComponent.h"
#include "Components/SphereComponent.h"
#include "GameFramework/FloatingPawnMovement.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"

ALiveSceneExplorerPawn::ALiveSceneExplorerPawn()
{
    PrimaryActorTick.bCanEverTick = true;

    CollisionRoot = CreateDefaultSubobject<USphereComponent>(TEXT("CollisionRoot"));
    CollisionRoot->InitSphereRadius(32.0f);
    CollisionRoot->SetCollisionProfileName(TEXT("Pawn"));
    RootComponent = CollisionRoot;

    ViewCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("ViewCamera"));
    ViewCamera->SetupAttachment(CollisionRoot);
    ViewCamera->bUsePawnControlRotation = true;

    MovementComp = CreateDefaultSubobject<UFloatingPawnMovement>(TEXT("MovementComp"));
    MovementComp->UpdatedComponent = CollisionRoot;
    MovementComp->MaxSpeed = BaseMoveSpeed;
    MovementComp->Acceleration = 4000.0f;
    MovementComp->Deceleration = 6000.0f;

    bUseControllerRotationYaw = true;
    bUseControllerRotationPitch = true;

    HomePreset.Name = TEXT("Home");
    HomePreset.Location = FVector(-600.0f, 0.0f, 220.0f);
    HomePreset.Rotation = FRotator(-10.0f, 0.0f, 0.0f);
    HomePreset.FieldOfView = 60.0f;
}

void ALiveSceneExplorerPawn::BeginPlay()
{
    Super::BeginPlay();
    ResetToHome();
}

void ALiveSceneExplorerPawn::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (CurrentMode == EExplorerNavMode::Walk)
    {
        SnapToWalkableGround();
        return;
    }
    if (CurrentMode == EExplorerNavMode::Orbit)
    {
        UpdateOrbitTransform();
        return;
    }
    if (CurrentMode == EExplorerNavMode::Tour)
    {
        UpdateTourTransform(DeltaSeconds);
    }
}

void ALiveSceneExplorerPawn::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
    Super::SetupPlayerInputComponent(PlayerInputComponent);
    if (!PlayerInputComponent)
    {
        return;
    }

    PlayerInputComponent->BindAxis(TEXT("MoveForward"), this, &ALiveSceneExplorerPawn::MoveForward);
    PlayerInputComponent->BindAxis(TEXT("MoveRight"), this, &ALiveSceneExplorerPawn::MoveRight);
    PlayerInputComponent->BindAxis(TEXT("MoveUp"), this, &ALiveSceneExplorerPawn::MoveUp);
    PlayerInputComponent->BindAxis(TEXT("Turn"), this, &ALiveSceneExplorerPawn::TurnYaw);
    PlayerInputComponent->BindAxis(TEXT("LookUp"), this, &ALiveSceneExplorerPawn::LookPitch);
    PlayerInputComponent->BindAxis(TEXT("SpeedWheel"), this, &ALiveSceneExplorerPawn::AdjustSpeedOrZoom);

    PlayerInputComponent->BindAction(TEXT("Sprint"), IE_Pressed, this, &ALiveSceneExplorerPawn::StartSprint);
    PlayerInputComponent->BindAction(TEXT("Sprint"), IE_Released, this, &ALiveSceneExplorerPawn::StopSprint);
    PlayerInputComponent->BindAction(TEXT("ResetHome"), IE_Pressed, this, &ALiveSceneExplorerPawn::ResetToHome);
    PlayerInputComponent->BindAction(TEXT("QuitApp"), IE_Pressed, this, &ALiveSceneExplorerPawn::QuitApplication);
    PlayerInputComponent->BindAction(TEXT("TogglePause"), IE_Pressed, this, &ALiveSceneExplorerPawn::ToggleWorldPause);
}

void ALiveSceneExplorerPawn::SetNavMode(EExplorerNavMode NewMode)
{
    CurrentMode = NewMode;
    if (CurrentMode == EExplorerNavMode::Walk)
    {
        SnapToWalkableGround();
    }
    if (CurrentMode == EExplorerNavMode::Orbit)
    {
        const FVector Offset = GetActorLocation() - OrbitPivot;
        OrbitDistance = FMath::Clamp(Offset.Size(), 150.0f, 12000.0f);
        const FRotator Dir = Offset.Rotation();
        OrbitYaw = Dir.Yaw;
        OrbitPitch = FMath::Clamp(Dir.Pitch, -80.0f, -5.0f);
        UpdateOrbitTransform();
    }
    if (CurrentMode == EExplorerNavMode::Tour)
    {
        TourElapsed = 0.0f;
    }
}

void ALiveSceneExplorerPawn::ResetToHome()
{
    CurrentMode = EExplorerNavMode::Fly;
    SetActorLocation(HomePreset.Location, false, nullptr, ETeleportType::TeleportPhysics);
    ViewCamera->SetFieldOfView(HomePreset.FieldOfView);
    if (AController* Ctrl = GetController())
    {
        Ctrl->SetControlRotation(HomePreset.Rotation);
    }
    if (bResetRestoresWorldTime && bWorldPaused)
    {
        ToggleWorldPause();
    }
}

void ALiveSceneExplorerPawn::JumpToPreset(int32 Index)
{
    if (!CameraPresets.IsValidIndex(Index))
    {
        return;
    }
    const FExplorerCameraPreset& Preset = CameraPresets[Index];
    CurrentMode = EExplorerNavMode::Fly;
    SetActorLocation(Preset.Location, false, nullptr, ETeleportType::TeleportPhysics);
    ViewCamera->SetFieldOfView(Preset.FieldOfView);
    if (AController* Ctrl = GetController())
    {
        Ctrl->SetControlRotation(Preset.Rotation);
    }
}

void ALiveSceneExplorerPawn::ApplyQualityTier(int32 TierIndex)
{
    UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr;
    if (!Settings)
    {
        return;
    }
    const int32 Clamped = FMath::Clamp(TierIndex, 0, 3);
    Settings->SetOverallScalabilityLevel(Clamped);
    Settings->ApplySettings(false);
}

void ALiveSceneExplorerPawn::ToggleWorldPause()
{
    bWorldPaused = !bWorldPaused;
    UGameplayStatics::SetGlobalTimeDilation(this, bWorldPaused ? 0.0001f : 1.0f);
}

void ALiveSceneExplorerPawn::QuitApplication()
{
    APlayerController* PC = Cast<APlayerController>(GetController());
    UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, false);
}

void ALiveSceneExplorerPawn::MoveForward(float Value)
{
    if (FMath::IsNearlyZero(Value) || CurrentMode == EExplorerNavMode::Orbit || CurrentMode == EExplorerNavMode::Tour)
    {
        return;
    }
    const FRotator Rot = GetControlRotation();
    const FRotator YawOnly(0.0f, Rot.Yaw, 0.0f);
    const FVector Dir = (CurrentMode == EExplorerNavMode::Walk)
        ? FRotationMatrix(YawOnly).GetUnitAxis(EAxis::X)
        : FRotationMatrix(Rot).GetUnitAxis(EAxis::X);
    AddMovementInput(Dir, Value);
}

void ALiveSceneExplorerPawn::MoveRight(float Value)
{
    if (FMath::IsNearlyZero(Value) || CurrentMode == EExplorerNavMode::Orbit || CurrentMode == EExplorerNavMode::Tour)
    {
        return;
    }
    const FRotator YawOnly(0.0f, GetControlRotation().Yaw, 0.0f);
    AddMovementInput(FRotationMatrix(YawOnly).GetUnitAxis(EAxis::Y), Value);
}

void ALiveSceneExplorerPawn::MoveUp(float Value)
{
    if (FMath::IsNearlyZero(Value) || CurrentMode != EExplorerNavMode::Fly)
    {
        return;
    }
    AddMovementInput(FVector::UpVector, Value);
}

void ALiveSceneExplorerPawn::TurnYaw(float Value)
{
    if (FMath::IsNearlyZero(Value))
    {
        return;
    }
    if (CurrentMode == EExplorerNavMode::Orbit)
    {
        OrbitYaw += Value * 2.0f;
        return;
    }
    AddControllerYawInput(Value);
}

void ALiveSceneExplorerPawn::LookPitch(float Value)
{
    if (FMath::IsNearlyZero(Value))
    {
        return;
    }
    if (CurrentMode == EExplorerNavMode::Orbit)
    {
        OrbitPitch = FMath::Clamp(OrbitPitch - Value * 1.5f, -80.0f, -5.0f);
        return;
    }
    AddControllerPitchInput(Value);
}

void ALiveSceneExplorerPawn::AdjustSpeedOrZoom(float Value)
{
    if (FMath::IsNearlyZero(Value))
    {
        return;
    }
    if (CurrentMode == EExplorerNavMode::Orbit)
    {
        OrbitDistance = FMath::Clamp(OrbitDistance - Value * 80.0f, 150.0f, 12000.0f);
        return;
    }
    SpeedScale = FMath::Clamp(SpeedScale * (Value > 0.0f ? 1.15f : 0.87f), 0.2f, 5.0f);
    MovementComp->MaxSpeed = BaseMoveSpeed * SpeedScale * (bSprintHeld ? 2.5f : 1.0f);
}

void ALiveSceneExplorerPawn::StartSprint()
{
    bSprintHeld = true;
    MovementComp->MaxSpeed = BaseMoveSpeed * SpeedScale * 2.5f;
}

void ALiveSceneExplorerPawn::StopSprint()
{
    bSprintHeld = false;
    MovementComp->MaxSpeed = BaseMoveSpeed * SpeedScale;
}

void ALiveSceneExplorerPawn::SnapToWalkableGround()
{
    FHitResult Hit;
    const FVector Loc = GetActorLocation();
    const FVector Start = Loc + FVector(0.0f, 0.0f, 220.0f);
    const FVector End = Loc - FVector(0.0f, 0.0f, 1200.0f);
    FCollisionQueryParams Params;
    Params.AddIgnoredActor(this);
    if (GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
    {
        SetActorLocation(FVector(Loc.X, Loc.Y, Hit.Location.Z + WalkEyeHeight));
    }
}

void ALiveSceneExplorerPawn::UpdateOrbitTransform()
{
    const FRotator ArmRot(OrbitPitch, OrbitYaw, 0.0f);
    const FVector TargetLoc = OrbitPivot - ArmRot.Vector() * OrbitDistance;
    SetActorLocation(TargetLoc);
    if (AController* Ctrl = GetController())
    {
        Ctrl->SetControlRotation((OrbitPivot - TargetLoc).Rotation());
    }
}

void ALiveSceneExplorerPawn::UpdateTourTransform(float DeltaSeconds)
{
    if (CameraPresets.Num() < 2)
    {
        return;
    }
    TourElapsed += DeltaSeconds * 0.12f;
    const int32 Count = CameraPresets.Num();
    const int32 Seg = FMath::FloorToInt(TourElapsed) % Count;
    const int32 Next = (Seg + 1) % Count;
    const float Alpha = FMath::SmoothStep(0.0f, 1.0f, FMath::Frac(TourElapsed));
    const FVector Loc = FMath::Lerp(CameraPresets[Seg].Location, CameraPresets[Next].Location, Alpha);
    const FRotator Rot = FMath::RInterpTo(CameraPresets[Seg].Rotation, CameraPresets[Next].Rotation, Alpha, 10.0f);
    SetActorLocation(Loc);
    if (AController* Ctrl = GetController())
    {
        Ctrl->SetControlRotation(Rot);
    }
}
