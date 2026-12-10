package org.alfonsmalci.luna;

public final class EngineSmoke {
    public static void main(String[] args) throws Exception {
        String model = args[0];
        String calculation = Engine.answer(model, "", "Responde solo con el resultado: 2 + 2.", 3, 32, Engine.start());
        verify(calculation.contains("4"), "Cálculo local", calculation);
        String memory = Engine.answer(model, "Memoria: Mi mascota se llama Coco.", "¿Cómo se llama mi mascota?", 3, 48, Engine.start());
        verify(memory.toLowerCase(java.util.Locale.ROOT).contains("coco"), "Lectura de memoria", memory);

        long oldRequest = Engine.start();
        long newRequest = Engine.start();
        Engine.cancel(oldRequest);
        String next = Engine.answer(model, "", "Responde solo con el resultado: 1 + 1.", 3, 32, newRequest);
        verify(next.contains("2"), "Aislamiento de cancelación", next);
        Engine.cancel(newRequest);
        verify(Engine.answer(model, "", "Hola", 1, 16, newRequest).isEmpty(), "Cancelación", "");
        try {
            Engine.answer(model + ".missing", "", "Hola", 1, 16, Engine.start());
            throw new AssertionError("El motor aceptó un modelo ausente.");
        } catch (java.io.IOException expected) {
            System.out.println("Modelo ausente: se rechazó correctamente.");
        }
    }

    private static void verify(boolean condition, String check, String answer) {
        if (!condition) throw new AssertionError(check + " falló: " + answer);
        System.out.println(check + ": OK. " + answer.strip());
    }
}
