if __package__:
    from .result_files import merge_main, merge_omitted_declarations
else:
    from result_files import merge_main, merge_omitted_declarations


def main():
    merge_main("Collection")


if __name__ == "__main__":
    main()
