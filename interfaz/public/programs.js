export const LIVE_MODELS = [
  {id:'single', label:'Uniciclo', processor:'uniciclo'},
  {id:'multi', label:'Multiciclo', processor:'multiciclo'},
  {id:'stall', label:'Segmentado con esperas', processor:'segmentado con stalls'},
];

export function verifyProcessor(id, frame) {
  if (LIVE_MODELS.find(model => model.id === id)?.processor !== frame.processor) {
    throw new Error('El servidor devolvió otro procesador. Reiniciá ArquiLab para cargar el motor actualizado.');
  }
}

export const PROGRAMS = [
  {
    "id": "suma",
    "title": "Suma y memoria",
    "file": "suma.s",
    "description": "Suma 7 + 5 y recupera el resultado desde memoria.",
    "source": "addi t0, zero, 7\naddi t1, zero, 5\nadd t2, t0, t1\nsw t2, 64(zero)\nlw a0, 64(zero)\nret"
  },
  {
    "id": "logica",
    "title": "Operaciones bit a bit",
    "file": "logica.s",
    "description": "Combina máscaras y desplazamientos con AND, XOR, OR y SLLI.",
    "source": "addi t0, zero, 12\nandi t1, t0, 10\nxori t2, t1, 3\nor t3, t0, t2\nslli a0, t3, 1\nret"
  },
  {
    "id": "salto",
    "title": "Salto condicional",
    "file": "salto.s",
    "description": "Una rama tomada omite una suma antes del retorno.",
    "source": "addi a0, zero, 1\nbeq a0, a0, destino\naddi a0, a0, 99\ndestino:\naddi a0, a0, 4\nret"
  },
  {
    "id": "producto",
    "title": "Multiplicación y división",
    "file": "producto.s",
    "description": "Calcula producto, cociente y residuo con la extensión M.",
    "source": "addi t0, zero, 7\naddi t1, zero, 3\nmul t2, t0, t1\ndiv t3, t0, t1\nrem t4, t0, t1\nadd a0, t2, t4\nret"
  }
];
