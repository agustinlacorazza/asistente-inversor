import { crearConfig } from "./eslint.reglas.mjs";

/** Igual que `eslint.config.mjs` pero sin las excepciones temporales: lo usa la prueba del trinquete. */
export default crearConfig({ conBaseline: false });
