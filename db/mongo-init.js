db = db.getSiblingDB(process.env.MONGO_CLIENTI_DB);

db.createUser(
    {
        user: process.env.MONGO_CLIENTI_USER,
        pwd: process.env.MONGO_CLIENTI_PASSWORD,
        roles: [
            {
                role: "readWrite",
                db: process.env.MONGO_CLIENTI_DB
            }
        ]
    }
);

db.createCollection("clienti", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: ["email"],
            properties: {
                email: {
                    bsonType: "string",
                    pattern: "^.+@.+\\..+$",
                    description: "Trebuie să fie un e-mail valid (obligatoriu)."
                },
                nume: {
                    bsonType: "string",
                    description: "Numele clientului."
                },
                prenume: {
                    bsonType: "string",
                    description: "Prenumele clientului."
                },
                bilete: {
                    bsonType: "array",
                    description: "Lista de bilete achiziționate.",
                    items: {
                        bsonType: "object",
                        required: ["cod_bilet"],
                        properties: {
                            cod_bilet: { bsonType: "string" },
                            detalii_eveniment: { bsonType: "string" }
                        }
                    }
                }
            }
        }
    }
});