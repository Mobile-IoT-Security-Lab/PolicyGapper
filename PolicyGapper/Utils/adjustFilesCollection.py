if __package__:
    from .result_files import adjust_main, remove_first_last_lines
else:
    from result_files import adjust_main, remove_first_last_lines


def main():
    adjust_main("Collection")


if __name__ == "__main__":
    main()
