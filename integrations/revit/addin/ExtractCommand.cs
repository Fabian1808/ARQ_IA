using System;
using System.IO;
using System.Windows.Forms;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace ArqAi.RevitAddin
{
    /// <summary>
    /// Comando externo de solo lectura para exportar habitaciones, puertas,
    /// ventanas y parametros vacios del modelo Revit activo.
    /// </summary>
    [Transaction(TransactionMode.ReadOnly)]
    public sealed class ExtractCommand : IExternalCommand
    {
        public Result Execute(
            ExternalCommandData commandData,
            ref string message,
            ElementSet elements
        )
        {
            var uiApp = commandData?.Application;
            var doc = uiApp?.ActiveUIDocument?.Document;
            if (doc == null)
            {
                TaskDialog.Show("ARQ-AI", "Abre un modelo de Revit antes de ejecutar este comando.");
                return Result.Cancelled;
            }

            try
            {
                var report = RevitModelExtractor.Extract(doc, uiApp.Application.VersionName);

                using (var dialog = new FolderBrowserDialog())
                {
                    dialog.Description = "Elige la carpeta donde guardar los archivos JSON y CSV de ARQ-AI";
                    dialog.ShowNewFolderButton = true;
                    if (dialog.ShowDialog() != DialogResult.OK || string.IsNullOrWhiteSpace(dialog.SelectedPath))
                    {
                        return Result.Cancelled;
                    }

                    var safeTitle = SanitizeFileName(report.SourceDocument);
                    var stamp = DateTime.UtcNow.ToString("yyyyMMdd-HHmmss");
                    var basePath = Path.Combine(dialog.SelectedPath, $"{safeTitle}_arqai_{stamp}");

                    var jsonPath = basePath + ".json";
                    var roomsCsvPath = basePath + "_habitaciones.csv";
                    var openingsCsvPath = basePath + "_puertas_ventanas.csv";

                    Exporters.WriteJson(report, jsonPath);
                    Exporters.WriteRoomsCsv(report, roomsCsvPath);
                    Exporters.WriteOpeningsCsv(report, openingsCsvPath);

                    TaskDialog.Show(
                        "ARQ-AI - Exportacion completada",
                        $"Modelo: {report.SourceDocument}\n" +
                        $"Habitaciones: {report.Rooms.Count}\n" +
                        $"Puertas y ventanas: {report.Openings.Count}\n" +
                        $"Advertencias: {report.Warnings.Count}\n\n" +
                        $"Archivos guardados:\n- {jsonPath}\n- {roomsCsvPath}\n- {openingsCsvPath}\n\n" +
                        "El modelo original no fue modificado."
                    );
                }

                return Result.Succeeded;
            }
            catch (Exception ex)
            {
                message = ex.Message;
                TaskDialog.Show("ARQ-AI - Error", $"No se pudo completar la extraccion:\n{ex.Message}");
                return Result.Failed;
            }
        }

        private static string SanitizeFileName(string raw)
        {
            var result = string.IsNullOrWhiteSpace(raw) ? "modelo" : raw.Trim();
            foreach (var ch in Path.GetInvalidFileNameChars())
            {
                result = result.Replace(ch, '_');
            }
            return result;
        }
    }
}
