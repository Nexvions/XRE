from downloader import check_git, download_repository
from input.url_validator import check_github_link
from repository.github_client import get_repository_info


def main():
    print("-----------------------")
    print("Welcome to XRE")
    print("-----------------------")

    url = input("Enter GitHub repository URL: ")
    is_valid, owner, repo = check_github_link(url)

    if is_valid:
        print("\nValid GitHub URL")
        print("Owner:", owner)
        print("Repository:", repo)

        repository_info = get_repository_info(owner, repo)

        if repository_info:
            print("\nRepository Information")
            print("Name:", repository_info["name"])
            print("Stars:", repository_info["stars"])
            print("Forks:", repository_info["forks"])

            choice = input(
                "\nDo you want to download repository files? (Y/N): "
            ).strip().lower()

            if choice == "y":
                git_path = check_git()
                if git_path is not None:
                    download_repository(url, git_path)
            elif choice == "n":
                print("Download cancelled.")
            else:
                print("Invalid choice. Please enter Y or N.")
    else:
        print("Invalid GitHub URL")


if __name__ == "__main__":
    main()
loop= input("Do you want to try again? (Y/N): ").strip().lower()
if loop == "y":   
        main()
elif loop == "n":
         print("Exiting program...")
         exit()
