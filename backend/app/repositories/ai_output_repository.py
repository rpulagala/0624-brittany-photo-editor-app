from sqlalchemy.orm import Session

from app.models.ai_output import AiOutput


def create_output(db: Session, *, output: AiOutput) -> AiOutput:
    db.add(output)
    db.flush()
    return output
