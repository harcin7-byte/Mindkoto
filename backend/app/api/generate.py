from fastapi import APIRouter, HTTPException, Query

from app.services.rag.output_generator import generate_study_outputs

router = APIRouter(
    prefix="/api/v1",
    tags=["Study Generation"]
)


@router.post("/sources/{source_id}/generate")
def generate_outputs(
    source_id: str,
    language: str = Query(default="English", min_length=1, max_length=50)
):
    try:
        return generate_study_outputs(source_id, language)

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Study generation failed: {str(error)}"
        )