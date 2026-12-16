#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "LiveSceneExplorerPawn.generated.h"

class UCameraComponent;
class UFloatingPawnMovement;
class USphereComponent;

UENUM(BlueprintType)
enum class EExplorerNavMode : uint8
{
    Fly,
    Walk,
    Orbit,
    Tour
};

USTRUCT(BlueprintType)
struct FExplorerCameraPreset
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    FName Name = NAME_None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    FVector Location = FVector::ZeroVector;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    FRotator Rotation = FRotator::ZeroRotator;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    float FieldOfView = 60.0f;
};

/**
 * Reusable runtime explorer pawn for C++ UE5 projects (requires a UE-compatible MSVC toolchain).
 * Supports Free Fly (F), Grounded Walk (G), Orbit (O), Guided Tour (P), Home reset,
 * numeric camera presets (1-5), speed adjustment, quality switching, motion pause, and clean Esc exit.
 */
UCLASS()
class ALiveSceneExplorerPawn : public APawn
{
    GENERATED_BODY()

public:
    ALiveSceneExplorerPawn();

    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

    UFUNCTION(BlueprintCallable, Category = "LiveScene|Navigation")
    void SetNavMode(EExplorerNavMode NewMode);

    UFUNCTION(BlueprintCallable, Category = "LiveScene|Navigation")
    void ResetToHome();

    UFUNCTION(BlueprintCallable, Category = "LiveScene|Navigation")
    void JumpToPreset(int32 Index);

    UFUNCTION(BlueprintCallable, Category = "LiveScene|Display")
    void ApplyQualityTier(int32 TierIndex);

    UFUNCTION(BlueprintCallable, Category = "LiveScene|Display")
    void ToggleWorldPause();

    UFUNCTION(BlueprintCallable, Category = "LiveScene|Display")
    void QuitApplication();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly)
    TObjectPtr<USphereComponent> CollisionRoot;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly)
    TObjectPtr<UCameraComponent> ViewCamera;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly)
    TObjectPtr<UFloatingPawnMovement> MovementComp;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "LiveScene|Camera")
    FExplorerCameraPreset HomePreset;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "LiveScene|Camera")
    TArray<FExplorerCameraPreset> CameraPresets;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "LiveScene|Navigation")
    FVector OrbitPivot = FVector::ZeroVector;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "LiveScene|Navigation")
    float OrbitDistance = 800.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "LiveScene|Navigation")
    float WalkEyeHeight = 168.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "LiveScene|Navigation")
    float BaseMoveSpeed = 600.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "LiveScene|Navigation")
    bool bResetRestoresWorldTime = false;

private:
    EExplorerNavMode CurrentMode = EExplorerNavMode::Fly;
    bool bSprintHeld = false;
    bool bWorldPaused = false;
    float SpeedScale = 1.0f;
    float OrbitYaw = 0.0f;
    float OrbitPitch = -20.0f;
    float TourElapsed = 0.0f;

    void MoveForward(float Value);
    void MoveRight(float Value);
    void MoveUp(float Value);
    void TurnYaw(float Value);
    void LookPitch(float Value);
    void AdjustSpeedOrZoom(float Value);
    void StartSprint();
    void StopSprint();
    void SnapToWalkableGround();
    void UpdateOrbitTransform();
    void UpdateTourTransform(float DeltaSeconds);
};
