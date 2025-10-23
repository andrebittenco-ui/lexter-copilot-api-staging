import uuid

import streamlit_authenticator as stauth

n_passwords = 1
passwords = [uuid.uuid4().hex for _ in range(n_passwords)]
hashed_passwords = stauth.Hasher(passwords).generate()
for password, hashed_password in zip(passwords, hashed_passwords):
    print(f"- password: `{password}`\n- hashed_password: `{hashed_password}`")
