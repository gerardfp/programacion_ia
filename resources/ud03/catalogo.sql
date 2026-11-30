CREATE TABLE productos (
  referencia text PRIMARY KEY, nombre text UNIQUE NOT NULL,
  superficie_caja numeric(6,2) NOT NULL, kg_caja integer NOT NULL,
  precio_centimos integer NOT NULL, existencias integer NOT NULL
);
INSERT INTO productos VALUES ('PAV-904-EXT','Marina',1.50,24,2400,80),
                             ('PAV-710-GEL','Pirineos',1.25,22,2800,18);
