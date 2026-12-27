# frozen_string_literal: true

module ArqAi
  module ArrayTool
    MAX_COPIES = 200

    # Coloca copias de un unico ComponentInstance seleccionado en una matriz regular.
    # Se envuelve en una unica operacion para permitir Deshacer (Ctrl+Z) en un paso.
    def self.run(model = Sketchup.active_model)
      selection = model.selection
      if selection.length != 1 || !selection.first.is_a?(Sketchup::ComponentInstance)
        UI.messagebox('Selecciona exactamente un componente (ComponentInstance) antes de usar esta herramienta.')
        return false
      end

      unit = ArqAi::Extractor.unit_info(model)
      unless unit[:known] && unit[:factor_from_inch]
        UI.messagebox('No se reconocieron las unidades del modelo. Configure Window -> Model Info -> Units.')
        return false
      end

      prompts = [
        'Copias en eje X (incluye original)',
        'Copias en eje Y (incluye original)',
        "Separacion en X (#{unit[:symbol]})",
        "Separacion en Y (#{unit[:symbol]})"
      ]
      defaults = [3, 1, 2.0, 2.0]
      values = UI.inputbox(prompts, defaults, 'ARQ-AI - Copias repetitivas')
      return false unless values

      count_x = values[0].to_i
      count_y = values[1].to_i
      step_x = values[2].to_f
      step_y = values[3].to_f

      if count_x < 1 || count_y < 1
        UI.messagebox('Las cantidades en X e Y deben ser mayores o iguales a 1.')
        return false
      end

      total_new = (count_x * count_y) - 1
      if total_new <= 0
        UI.messagebox('No hay copias nuevas por crear (1 x 1).')
        return false
      end
      if total_new > MAX_COPIES
        UI.messagebox("Limite de seguridad: maximo #{MAX_COPIES} copias por operacion (solicitaste #{total_new}).")
        return false
      end

      confirm = UI.messagebox(
        "Se crearan #{total_new} copias del componente seleccionado.\n" \
        "Puedes revertir todo con Ctrl+Z.\n\nContinuar?",
        MB_YESNO
      )
      return false unless confirm == IDYES

      source = selection.first
      factor = unit[:factor_from_inch]
      dx_inch = step_x / factor
      dy_inch = step_y / factor

      model.start_operation('ARQ-AI: Colocar copias', true)
      begin
        count_x.times do |ix|
          count_y.times do |iy|
            next if ix == 0 && iy == 0

            offset = Geom::Vector3d.new(ix * dx_inch, iy * dy_inch, 0)
            transform = Geom::Transformation.translation(offset) * source.transformation
            model.active_entities.add_instance(source.definition, transform)
          end
        end
        model.commit_operation
        true
      rescue StandardError => err
        model.abort_operation
        UI.messagebox("No se pudieron colocar las copias: #{err.message}")
        false
      end
    end
  end
end
