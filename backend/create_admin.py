from getpass import getpass

from fastapi import HTTPException
from pydantic import ValidationError

from backend.database import init_db, SessionLocal
from backend.auth import RegisterRequest, create_user


def main():

    init_db()

    print("\n=== OpsPilot AI - Administrator Setup ===\n")

    username = input("Admin username: ").strip().lower()

    password = getpass(
        "Admin password (minimum 12 characters): "
    )

    confirmation = getpass("Confirm password: ")

    if password != confirmation:
        print("ERROR: Passwords do not match.")
        return 1

    try:
        request = RegisterRequest(
            username=username,
            password=password,
            role="admin"
        )

        with SessionLocal() as db:
            user = create_user(db, request)

            print(
                f"\nSUCCESS: Administrator '{user.username}' "
                "created successfully."
            )

        return 0

    except ValidationError as error:
        print("\nERROR: Invalid registration details.")

        for issue in error.errors():
            field = ".".join(map(str, issue["loc"]))
            print(f"- {field}: {issue['msg']}")

        return 1

    except HTTPException as error:
        print(f"\nERROR: {error.detail}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())