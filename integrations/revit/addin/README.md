# ARQ-AI — Complemento C# para Revit (Windows)

Complemento de **solo lectura** (`TransactionMode.ReadOnly`) que extrae informacion basica de un modelo `.rvt` sin modificar ningun elemento ni ejecutar operaciones desde hilos secundarios.

## Que extrae

- **Habitaciones (`Rooms`):** `ElementId`, `UniqueId`, numero, nombre, nivel, estado (`Placed`, `Unenclosed`, `NotPlaced`), area (`m2`) y perimetro (`m`), convertidos explicitamente desde las unidades internas de Revit (`ft` / `ft2`).
- **Puertas y ventanas (`OST_Doors`, `OST_Windows`):** `ElementId`, `UniqueId`, categoria, familia, tipo, nivel, marca (`Mark`), comentarios, ancho y alto (`m`).
- **Parametros vacios:** lista por elemento (`Name`, `Number`, `Level`, `Mark`, `Comments`, `Width`, `Height`).
- **Exportacion:** genera tres archivos UTF-8 en la carpeta que elijas:
  - `<modelo>_arqai_<fecha>.json`
  - `<modelo>_arqai_<fecha>_habitaciones.csv`
  - `<modelo>_arqai_<fecha>_puertas_ventanas.csv`

## Como compilar en Windows

Requisitos: [.NET SDK](https://dotnet.microsoft.com/download) (8.0 o Visual Studio 2022) y Autodesk Revit instalado.

### Revit 2025 / 2026 (.NET 8)

```powershell
cd integrations\revit\addin
dotnet build -c Release -p:TargetFramework=net8.0-windows -p:RevitApiPath="C:\Program Files\Autodesk\Revit 2025"
```

### Revit 2023 / 2024 (.NET Framework 4.8)

```powershell
cd integrations\revit\addin
dotnet build -c Release -p:TargetFramework=net48 -p:RevitApiPath="C:\Program Files\Autodesk\Revit 2024"
```

## Como instalar en Revit (Windows)

1. Copia `bin\Release\<target>\ArqAi.RevitAddin.dll` y `ArqAi.RevitAddin.addin` en:
   `%APPDATA%\Autodesk\Revit\Addins\<AÑO>\`
   *(por ejemplo, `%APPDATA%\Autodesk\Revit\Addins\2025\`)*
2. Abre una **copia** de tu modelo `.rvt`.
3. En la pestana **Add-Ins -> External Tools**, ejecuta **ARQ-AI: Exportar habitaciones, puertas y ventanas**.

## Reglas de seguridad

- Solo usa `TransactionMode.ReadOnly`; nunca modifica el modelo.
- Todo acceso a la API de Revit ocurre dentro de `IExternalCommand.Execute`.
- No tiene dependencias NuGet externas (solo `RevitAPI.dll` y `RevitAPIUI.dll` de tu instalacion).

## Estado de verificacion

- Validado estaticamente (XML de `.csproj`/`.addin`, llaves balanceadas, `TransactionMode.ReadOnly` y ausencia de transacciones de escritura) mediante `pytest`.
- **No compilado ni probado dentro de Revit real** en el entorno Linux de desarrollo (no hay SDK/licencia de Revit); compilar y probar sobre una copia de `.rvt` en Windows.
